from pydantic import BaseModel, Field


class CategoryConstraint(BaseModel):
    min_minutes: float | None = None
    max_minutes: float | None = None
    min_value: float | None = None   # e.g. min population, min elevation
    max_value: float | None = None   # e.g. max passengers/year


# Keep old name as alias for backwards compat
DriveTimeConstraint = CategoryConstraint


class AnalyzePointRequest(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)
    constraints: dict[str, CategoryConstraint]


class HeatmapBounds(BaseModel):
    min_lat: float
    max_lat: float
    min_lng: float
    max_lng: float


class HeatmapRequest(BaseModel):
    constraints: dict[str, CategoryConstraint]
    bounds: HeatmapBounds | None = None
    spacing_km: float = Field(default=50.0, ge=5.0, le=200.0)


class HeatmapPoint(BaseModel):
    lat: float
    lng: float
    score: float
    passes_all: bool


class HeatmapResponse(BaseModel):
    points: list[HeatmapPoint]
    total: int
    spacing_km: float


class NearbyPOI(BaseModel):
    name: str
    drive_minutes: float | None
    straight_line_km: float


class CategoryResult(BaseModel):
    enabled: bool
    satisfies: bool
    nearest: NearbyPOI | None
    top_results: list[NearbyPOI]


class AnalyzePointResponse(BaseModel):
    lat: float
    lng: float
    satisfies_all: bool
    results: dict[str, CategoryResult]
