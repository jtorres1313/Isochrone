import { useState } from "react";
import { fetchHeatmap } from "../api/heatmap";
import type { HeatmapRequest, HeatmapResponse } from "../types";

export function useHeatmap() {
  const [data, setData] = useState<HeatmapResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function update(request: HeatmapRequest) {
    if (Object.keys(request.constraints).length === 0) return;
    setLoading(true);
    setError(null);
    try {
      // Coarse pass first (50km)
      const coarse = await fetchHeatmap({ ...request, spacing_km: 50 });
      setData(coarse);

      // Then refine to 25km in background
      const fine = await fetchHeatmap({ ...request, spacing_km: 25 });
      setData(fine);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unknown error");
    } finally {
      setLoading(false);
    }
  }

  function clear() {
    setData(null);
    setError(null);
  }

  return { data, loading, error, update, clear };
}
