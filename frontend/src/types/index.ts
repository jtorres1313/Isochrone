export type Category = "airport" | "hospital" | "grocery" | "city" | "theater" | "park" | "peak" | "school";

export const CATEGORY_LABELS: Record<Category, string> = {
  airport: "Commercial Airports",
  hospital: "Hospitals",
  grocery: "Grocery Stores",
  city: "Large Cities",
  theater: "Movie Theaters",
  park: "National/State Parks",
  peak: "Mountain Peaks",
  school: "Public Schools",
};

export const CATEGORY_COLORS: Record<Category, string> = {
  airport: "#3b82f6",
  hospital: "#ef4444",
  grocery: "#22c55e",
  city: "#f59e0b",
  theater: "#a855f7",
  park: "#10b981",
  peak: "#94a3b8",
  school: "#f97316",
};

// numeric_value label shown in the slider (e.g. "population", "elevation (ft)")
export const CATEGORY_NUMERIC_LABEL: Partial<Record<Category, string>> = {
  airport: "Passengers/year",
  city: "Population",
  peak: "Elevation (ft)",
};

export interface CategoryConstraint {
  min_minutes: number | null;
  max_minutes: number | null;
  min_value: number | null;  // population, elevation, passengers
  max_value: number | null;
}

// Alias for backwards compat
export type DriveTimeConstraint = CategoryConstraint;

export interface AnalyzePointRequest {
  lat: number;
  lng: number;
  constraints: Partial<Record<Category, CategoryConstraint>>;
}

export interface NearbyPOI {
  name: string;
  drive_minutes: number | null;
  straight_line_km: number;
}

export interface CategoryResult {
  enabled: boolean;
  satisfies: boolean;
  nearest: NearbyPOI | null;
  top_results: NearbyPOI[];
}

export interface AnalyzePointResponse {
  lat: number;
  lng: number;
  satisfies_all: boolean;
  results: Partial<Record<Category, CategoryResult>>;
}

// Heatmap types
export interface HeatmapBounds {
  min_lat: number;
  max_lat: number;
  min_lng: number;
  max_lng: number;
}

export interface HeatmapRequest {
  constraints: Partial<Record<Category, CategoryConstraint>>;
  bounds: HeatmapBounds | null;
  spacing_km: number;
}

export interface HeatmapPoint {
  lat: number;
  lng: number;
  score: number;
  passes_all: boolean;
}

export interface HeatmapResponse {
  points: HeatmapPoint[];
  total: number;
  spacing_km: number;
}
