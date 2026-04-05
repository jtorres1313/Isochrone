from fastapi import APIRouter

from app.api.v1.endpoints import analyze, heatmap

router = APIRouter(prefix="/api/v1")
router.include_router(analyze.router, tags=["analyze"])
router.include_router(heatmap.router, tags=["heatmap"])
