from pydantic import BaseModel, Field


class DriveTimeConstraint(BaseModel):
    min_minutes: float | None = None
    max_minutes: float | None = None


class AnalyzePointRequest(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)
    constraints: dict[str, DriveTimeConstraint]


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
