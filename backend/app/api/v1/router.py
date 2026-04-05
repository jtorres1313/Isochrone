from fastapi import APIRouter

from app.api.v1.endpoints import analyze

router = APIRouter(prefix="/api/v1")
router.include_router(analyze.router, tags=["analyze"])
