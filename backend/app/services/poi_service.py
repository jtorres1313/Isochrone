"""POI queries via PostGIS."""

from sqlalchemy import text
from sqlalchemy.orm import Session


def get_nearest_pois(
    db: Session,
    lat: float,
    lng: float,
    category: str,
    limit: int = 10,
) -> list[dict]:
    """Return the nearest POIs in a category, ordered by straight-line distance."""
    result = db.execute(
        text("""
            SELECT
                id,
                name,
                ST_X(geog::geometry) AS lng,
                ST_Y(geog::geometry) AS lat,
                ST_Distance(
                    geog,
                    ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography
                ) / 1000.0 AS distance_km
            FROM pois
            WHERE category = :category
            ORDER BY geog <-> ST_SetSRID(ST_MakePoint(:lng, :lat), 4326)::geography
            LIMIT :limit
        """),
        {"lat": lat, "lng": lng, "category": category, "limit": limit},
    )
    rows = result.mappings().all()
    return [dict(r) for r in rows]
