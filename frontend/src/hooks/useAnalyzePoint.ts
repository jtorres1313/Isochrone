import { useState } from "react";
import { analyzePoint } from "../api/client";
import type { AnalyzePointRequest, AnalyzePointResponse } from "../types";

export function useAnalyzePoint() {
  const [data, setData] = useState<AnalyzePointResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function analyze(request: AnalyzePointRequest) {
    setLoading(true);
    setError(null);
    try {
      const result = await analyzePoint(request);
      setData(result);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unknown error");
    } finally {
      setLoading(false);
    }
  }

  return { data, loading, error, analyze };
}
