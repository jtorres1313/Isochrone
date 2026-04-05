export type Category = "airport" | "hospital" | "grocery" | "city" | "theater";

export const CATEGORY_LABELS: Record<Category, string> = {
  airport: "Commercial Airports",
  hospital: "Hospitals",
  grocery: "Grocery Stores",
  city: "Large Cities",
  theater: "Movie Theaters",
};

export const CATEGORY_COLORS: Record<Category, string> = {
  airport: "#3b82f6",
  hospital: "#ef4444",
  grocery: "#22c55e",
  city: "#f59e0b",
  theater: "#a855f7",
};

export interface DriveTimeConstraint {
  min_minutes: number | null;
  max_minutes: number | null;
}

export interface AnalyzePointRequest {
  lat: number;
  lng: number;
  constraints: Partial<Record<Category, DriveTimeConstraint>>;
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
