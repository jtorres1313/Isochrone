import type { HeatmapRequest, HeatmapResponse } from "../types";

const BASE_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export async function fetchHeatmap(request: HeatmapRequest): Promise<HeatmapResponse> {
  const response = await fetch(`${BASE_URL}/api/v1/heatmap`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(`Heatmap API error ${response.status}: ${text}`);
  }

  return response.json();
}
