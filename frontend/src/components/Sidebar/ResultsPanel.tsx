import type { AnalyzePointResponse, Category } from "../../types";
import { CATEGORY_LABELS, CATEGORY_COLORS } from "../../types";

interface Props {
  result: AnalyzePointResponse;
  loading: boolean;
}

const CATEGORIES: Category[] = ["airport", "hospital", "grocery", "city", "theater"];

export function ResultsPanel({ result, loading }: Props) {
  if (loading) {
    return <div className="results-panel loading">Analyzing point...</div>;
  }

  return (
    <div className="results-panel">
      <div className={`overall-badge ${result.satisfies_all ? "pass" : "fail"}`}>
        {result.satisfies_all ? "✓ Satisfies all rules" : "✗ Doesn't satisfy all rules"}
      </div>

      {CATEGORIES.map((cat) => {
        const r = result.results[cat];
        if (!r) return null;

        const color = CATEGORY_COLORS[cat];
        const nearest = r.nearest;

        return (
          <div key={cat} className={`result-card ${r.satisfies ? "pass" : "fail"}`}>
            <div className="result-header">
              <span className="category-dot" style={{ background: color }} />
              <span className="result-category">{CATEGORY_LABELS[cat]}</span>
              <span className={`result-badge ${r.satisfies ? "pass" : "fail"}`}>
                {r.satisfies ? "✓" : "✗"}
              </span>
            </div>

            {nearest ? (
              <div className="result-detail">
                <div className="nearest-name">{nearest.name}</div>
                <div className="nearest-times">
                  {nearest.drive_minutes !== null ? (
                    <span className="drive-time">{nearest.drive_minutes} min drive</span>
                  ) : (
                    <span className="drive-time muted">{nearest.straight_line_km} km away (no drive time)</span>
                  )}
                </div>
              </div>
            ) : (
              <div className="result-detail muted">No data for this category</div>
            )}
          </div>
        );
      })}

      <div className="result-coords">
        {result.lat.toFixed(4)}°, {result.lng.toFixed(4)}°
      </div>
    </div>
  );
}
