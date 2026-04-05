"""Grid generation and heatmap scoring via PostGIS.

Strategy:
- Generate a lat/lng grid across the given bounds (or continental US default)
- For each grid point, compute straight-line distance to nearest POI in each enabled category
- Apply constraints from most to least restrictive (cascading filter — prune failing points early)
- Return scored points: score = fraction of constraints satisfied (1.0 = all pass)
"""

import math
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

# Continental US bounds (+ some padding)
US_BOUNDS = {"min_lat": 24.5, "max_lat": 49.5, "min_lng": -125.0, "max_lng": -66.5}


def generate_grid(
    spacing_km: float,
    bounds: dict | None = None,
) -> list[tuple[float, float]]:
    """Generate a lat/lng grid within the given bounds at spacing_km intervals."""
    b = bounds or US_BOUNDS
    # Convert km spacing to approximate degrees (1 degree lat ≈ 111 km)
    lat_step = spacing_km / 111.0
    # lng step varies by latitude — use midpoint latitude for approximation
    mid_lat = (b["min_lat"] + b["max_lat"]) / 2
    lng_step = spacing_km / (111.0 * math.cos(math.radians(mid_lat)))

    points = []
    lat = b["min_lat"]
    while lat <= b["max_lat"]:
        lng = b["min_lng"]
        while lng <= b["max_lng"]:
            points.append((round(lat, 4), round(lng, 4)))
            lng += lng_step
        lat += lat_step
    return points


def _estimate_category_restrictiveness(
    db: Session,
    category: str,
    constraint: dict,
) -> float:
    """Return an estimated pass rate (0–1) for a category+constraint combo.

    Lower = more restrictive = should be evaluated first.
    Estimated by counting POIs and inferring coverage density.
    """
    count = db.execute(
        text("SELECT COUNT(*) FROM pois WHERE category = :cat"),
        {"cat": category},
    ).scalar() or 1

    # Fewer POIs = sparser coverage = more restrictive (lower pass rate)
    # Also factor in tight max constraints (small max = hard to satisfy)
    base = count / 100_000.0  # normalize: 100K POIs ≈ 1.0 (not restrictive)

    max_min = constraint.get("max_minutes")
    min_min = constraint.get("min_minutes")

    if max_min is not None and max_min < 30:
        base *= 0.3  # very tight max = very restrictive
    elif max_min is not None and max_min < 60:
        base *= 0.6
    if min_min is not None and min_min > 120:
        base *= 0.4  # large min = hard to be far enough away

    return base


def compute_heatmap(
    db: Session,
    constraints: dict[str, dict],
    bounds: dict | None = None,
    spacing_km: float = 50.0,
) -> list[dict[str, Any]]:
    """Compute heatmap grid points with scores.

    constraints: {category: {min_minutes, max_minutes, min_value, max_value}}
    Returns: [{lat, lng, score, details: {category: {dist_km, passes}}}]
    """
    if not constraints:
        return []

    points = generate_grid(spacing_km, bounds)
    if not points:
        return []

    # Sort categories from most to least restrictive (cascading filter)
    ranked = sorted(
        constraints.items(),
        key=lambda kv: _estimate_category_restrictiveness(db, kv[0], kv[1]),
    )

    # Build a single batched PostGIS query using CROSS JOIN LATERAL for all categories
    # This avoids N round-trips to the DB per grid point
    results = _batch_nearest_distances(db, points, [cat for cat, _ in ranked], bounds)

    # Score each point: apply constraints cascade
    scored = []
    for point_key, cat_distances in results.items():
        lat, lng = point_key
        details = {}
        passed = 0
        failed = False

        for cat, constraint in ranked:
            dist_km = cat_distances.get(cat)
            numeric = cat_distances.get(f"{cat}_numeric")

            passes = _check_constraint(dist_km, numeric, constraint)
            details[cat] = {"dist_km": round(dist_km, 1) if dist_km else None, "passes": passes}

            if passes:
                passed += 1
            else:
                failed = True
                # Cascading: once a point fails, still record it but mark score low
                break

        total = len(ranked)
        score = passed / total if total > 0 else 0.0

        scored.append({
            "lat": lat,
            "lng": lng,
            "score": round(score, 3),
            "passes_all": not failed and passed == total,
            "details": details,
        })

    return scored


def _batch_nearest_distances(
    db: Session,
    points: list[tuple[float, float]],
    categories: list[str],
    bounds: dict | None,
) -> dict[tuple, dict]:
    """Query nearest POI straight-line distance for all grid points × all categories in one pass.

    Uses a values table + CROSS JOIN LATERAL for efficiency.
    Returns {(lat, lng): {category: dist_km, ...}}
    """
    if not points or not categories:
        return {}

    b = bounds or US_BOUNDS
    # Build VALUES list for the grid points
    values_sql = ", ".join(
        f"({lat}::float, {lng}::float)" for lat, lng in points
    )

    # Build LATERAL subquery for each category
    lateral_parts = []
    for cat in categories:
        lateral_parts.append(f"""
            CROSS JOIN LATERAL (
                SELECT
                    ST_Distance(
                        p_{cat}.geog,
                        ST_SetSRID(ST_MakePoint(g.lng, g.lat), 4326)::geography
                    ) / 1000.0 AS dist_km_{cat},
                    p_{cat}.numeric_value AS numeric_{cat}
                FROM pois p_{cat}
                WHERE p_{cat}.category = '{cat}'
                ORDER BY p_{cat}.geog <-> ST_SetSRID(ST_MakePoint(g.lng, g.lat), 4326)::geography
                LIMIT 1
            ) nearest_{cat}
        """)

    select_cols = ["g.lat", "g.lng"] + [
        f"nearest_{cat}.dist_km_{cat}, nearest_{cat}.numeric_{cat}"
        for cat in categories
    ]

    query = f"""
        SELECT {', '.join(select_cols)}
        FROM (VALUES {values_sql}) AS g(lat, lng)
        {' '.join(lateral_parts)}
    """

    rows = db.execute(text(query)).mappings().all()

    result = {}
    for row in rows:
        key = (float(row["lat"]), float(row["lng"]))
        cat_data = {}
        for cat in categories:
            cat_data[cat] = row[f"dist_km_{cat}"]
            cat_data[f"{cat}_numeric"] = row[f"numeric_{cat}"]
        result[key] = cat_data

    return result


def _check_constraint(dist_km: float | None, numeric_value: float | None, constraint: dict) -> bool:
    """Check whether a grid point passes a single category constraint."""
    # Drive-time constraints (approximated as straight-line: 1 min ≈ 1.2 km at ~72 km/h avg)
    KM_PER_MINUTE = 1.2

    min_min = constraint.get("min_minutes")
    max_min = constraint.get("max_minutes")
    min_val = constraint.get("min_value")
    max_val = constraint.get("max_value")

    if dist_km is not None:
        approx_minutes = dist_km / KM_PER_MINUTE
        if min_min is not None and approx_minutes < min_min:
            return False
        if max_min is not None and approx_minutes > max_min:
            return False

    if numeric_value is not None:
        if min_val is not None and numeric_value < min_val:
            return False
        if max_val is not None and numeric_value > max_val:
            return False

    return True
