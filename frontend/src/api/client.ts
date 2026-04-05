import type { AnalyzePointRequest, AnalyzePointResponse } from "../types";

const BASE_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export async function analyzePoint(
  request: AnalyzePointRequest
): Promise<AnalyzePointResponse> {
  const response = await fetch(`${BASE_URL}/api/v1/analyze-point`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(request),
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(`API error ${response.status}: ${text}`);
  }

  return response.json();
}
