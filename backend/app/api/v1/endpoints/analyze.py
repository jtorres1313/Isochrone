from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.analyze import (
    AnalyzePointRequest,
    AnalyzePointResponse,
    CategoryResult,
    NearbyPOI,
)
from app.services import ors_client, poi_service

router = APIRouter()

CATEGORIES = ["airport", "hospital", "grocery", "city", "theater"]


@router.post("/analyze-point", response_model=AnalyzePointResponse)
def analyze_point(request: AnalyzePointRequest, db: Session = Depends(get_db)):
    results: dict[str, CategoryResult] = {}
    all_satisfied = True

    for category in CATEGORIES:
        constraint = request.constraints.get(category)
        if constraint is None:
            # Category not in request — skip
            continue

        pois = poi_service.get_nearest_pois(db, request.lat, request.lng, category)

        if not pois:
            results[category] = CategoryResult(
                enabled=True,
                satisfies=True,  # no data = can't fail
                nearest=None,
                top_results=[],
            )
            continue

        # Get actual drive times from ORS (lng, lat for ORS convention)
        source = (request.lng, request.lat)
        destinations = [(p["lng"], p["lat"]) for p in pois]
        drive_times = ors_client.get_drive_times(source, destinations)

        top_results = []
        for poi, minutes in zip(pois, drive_times):
            top_results.append(
                NearbyPOI(
                    name=poi["name"],
                    drive_minutes=minutes,
                    straight_line_km=round(poi["distance_km"], 1),
                )
            )

        nearest = top_results[0] if top_results else None
        nearest_minutes = nearest.drive_minutes if nearest else None

        satisfies = _check_constraint(nearest_minutes, constraint.min_minutes, constraint.max_minutes)
        if not satisfies:
            all_satisfied = False

        results[category] = CategoryResult(
            enabled=True,
            satisfies=satisfies,
            nearest=nearest,
            top_results=top_results[:5],
        )

    return AnalyzePointResponse(
        lat=request.lat,
        lng=request.lng,
        satisfies_all=all_satisfied,
        results=results,
    )


def _check_constraint(
    drive_minutes: float | None,
    min_minutes: float | None,
    max_minutes: float | None,
) -> bool:
    if drive_minutes is None:
        return True  # No drive time data — can't fail
    if min_minutes is not None and drive_minutes < min_minutes:
        return False
    if max_minutes is not None and drive_minutes > max_minutes:
        return False
    return True
