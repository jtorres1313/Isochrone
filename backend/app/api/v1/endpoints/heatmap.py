from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.analyze import HeatmapRequest, HeatmapResponse, HeatmapPoint
from app.services.grid_service import compute_heatmap

router = APIRouter()


@router.post("/heatmap", response_model=HeatmapResponse)
def generate_heatmap(request: HeatmapRequest, db: Session = Depends(get_db)):
    bounds = request.bounds.model_dump() if request.bounds else None

    # Convert pydantic constraint models to plain dicts for grid_service
    constraints = {
        cat: c.model_dump()
        for cat, c in request.constraints.items()
    }

    points = compute_heatmap(
        db=db,
        constraints=constraints,
        bounds=bounds,
        spacing_km=request.spacing_km,
    )

    return HeatmapResponse(
        points=[HeatmapPoint(**p) for p in points],
        total=len(points),
        spacing_km=request.spacing_km,
    )
