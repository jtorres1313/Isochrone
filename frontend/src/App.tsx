import { useState } from "react";
import { MapView } from "./components/Map/MapView";
import { ConstraintPanel } from "./components/Sidebar/ConstraintPanel";
import { ResultsPanel } from "./components/Sidebar/ResultsPanel";
import { useAnalyzePoint } from "./hooks/useAnalyzePoint";
import { useHeatmap } from "./hooks/useHeatmap";
import type { Category, CategoryConstraint, HeatmapBounds } from "./types";
import "./App.css";

const CATEGORIES: Category[] = ["airport", "hospital", "grocery", "city", "theater", "park", "peak", "school"];

const DEFAULT_CONSTRAINTS: Record<Category, CategoryConstraint> = {
  airport:  { min_minutes: 60,  max_minutes: null, min_value: null, max_value: null },
  hospital: { min_minutes: null, max_minutes: 60,  min_value: null, max_value: null },
  grocery:  { min_minutes: 30,  max_minutes: null, min_value: null, max_value: null },
  city:     { min_minutes: 60,  max_minutes: null, min_value: null, max_value: null },
  theater:  { min_minutes: null, max_minutes: null, min_value: null, max_value: null },
  park:     { min_minutes: null, max_minutes: null, min_value: null, max_value: null },
  peak:     { min_minutes: null, max_minutes: null, min_value: null, max_value: null },
  school:   { min_minutes: null, max_minutes: null, min_value: null, max_value: null },
};

const DEFAULT_ENABLED: Record<Category, boolean> = {
  airport: true,
  hospital: true,
  grocery: false,
  city: true,
  theater: false,
  park: false,
  peak: false,
  school: false,
};

interface ClickedPoint {
  lat: number;
  lng: number;
  satisfies_all?: boolean;
}

export default function App() {
  const [enabled, setEnabled] = useState<Record<Category, boolean>>(DEFAULT_ENABLED);
  const [constraints, setConstraints] = useState<Record<Category, CategoryConstraint>>(DEFAULT_CONSTRAINTS);
  const [clickedPoint, setClickedPoint] = useState<ClickedPoint | null>(null);
  const [drawnBounds, setDrawnBounds] = useState<HeatmapBounds | null>(null);

  const { data: analyzeData, loading: analyzeLoading, error: analyzeError, analyze } = useAnalyzePoint();
  const { data: heatmapData, loading: heatmapLoading, error: heatmapError, update: updateHeatmap } = useHeatmap();

  function handleToggle(category: Category) {
    setEnabled((prev) => ({ ...prev, [category]: !prev[category] }));
  }

  function handleConstraintChange(category: Category, constraint: CategoryConstraint) {
    setConstraints((prev) => ({ ...prev, [category]: constraint }));
  }

  async function handlePointClick(lat: number, lng: number) {
    setClickedPoint({ lat, lng });
    const activeConstraints = Object.fromEntries(
      CATEGORIES.filter((c) => enabled[c]).map((c) => [c, constraints[c]])
    ) as Partial<Record<Category, CategoryConstraint>>;
    await analyze({ lat, lng, constraints: activeConstraints });
  }

  async function handleUpdateMap() {
    const activeConstraints = Object.fromEntries(
      CATEGORIES.filter((c) => enabled[c]).map((c) => [c, constraints[c]])
    ) as Partial<Record<Category, CategoryConstraint>>;
    await updateHeatmap({ constraints: activeConstraints, bounds: drawnBounds, spacing_km: 50 });
  }

  const displayPoint = analyzeData
    ? { lat: analyzeData.lat, lng: analyzeData.lng, satisfies_all: analyzeData.satisfies_all }
    : clickedPoint;

  const anyEnabled = CATEGORIES.some((c) => enabled[c]);
  const isLoading = analyzeLoading || heatmapLoading;

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="sidebar-header">
          <h1>Remote Land Finder</h1>
          <p>Set rules, then hit <strong>Update Map</strong> to see qualifying zones.</p>
        </div>

        <div className="sidebar-actions">
          <button
            className="update-btn"
            onClick={handleUpdateMap}
            disabled={isLoading || !anyEnabled}
          >
            {heatmapLoading ? "Updating…" : "Update Map"}
          </button>
          {drawnBounds && (
            <span className="region-badge">Region selected</span>
          )}
        </div>

        <div className="sidebar-body">
          <ConstraintPanel
            enabled={enabled}
            constraints={constraints}
            onToggle={handleToggle}
            onConstraintChange={handleConstraintChange}
          />

          {(analyzeError || heatmapError) && (
            <div className="error-banner">{analyzeError || heatmapError}</div>
          )}

          {(analyzeLoading || analyzeData) && (
            <div className="results-section">
              <h2>Point Analysis</h2>
              <p className="subtitle">Click any map point for exact drive times.</p>
              {analyzeLoading ? (
                <div className="loading-indicator">Analyzing…</div>
              ) : analyzeData ? (
                <ResultsPanel result={analyzeData} loading={analyzeLoading} />
              ) : null}
            </div>
          )}

          {heatmapData && (
            <div className="heatmap-stats">
              <span className="stat-pass">
                {heatmapData.points.filter((p) => p.passes_all).length} qualifying zones
              </span>
              <span className="stat-total"> / {heatmapData.total} sampled</span>
            </div>
          )}
        </div>
      </aside>

      <main className="map-container">
        <MapView
          onPointClick={handlePointClick}
          onBoundsChange={setDrawnBounds}
          clickedPoint={displayPoint}
          heatmapPoints={heatmapData?.points ?? []}
          loading={analyzeLoading}
        />
        {heatmapLoading && (
          <div className="map-loading-overlay">Generating heatmap…</div>
        )}
      </main>
    </div>
  );
}
