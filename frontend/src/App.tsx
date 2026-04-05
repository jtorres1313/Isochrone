import { useState } from "react";
import { MapView } from "./components/Map/MapView";
import { ConstraintPanel } from "./components/Sidebar/ConstraintPanel";
import { ResultsPanel } from "./components/Sidebar/ResultsPanel";
import { useAnalyzePoint } from "./hooks/useAnalyzePoint";
import type { Category, DriveTimeConstraint } from "./types";
import "./App.css";

const CATEGORIES: Category[] = ["airport", "hospital", "grocery", "city", "theater"];

const DEFAULT_CONSTRAINTS: Record<Category, DriveTimeConstraint> = {
  airport: { min_minutes: 60, max_minutes: null },
  hospital: { min_minutes: null, max_minutes: 60 },
  grocery: { min_minutes: 30, max_minutes: null },
  city: { min_minutes: 60, max_minutes: null },
  theater: { min_minutes: null, max_minutes: null },
};

const DEFAULT_ENABLED: Record<Category, boolean> = {
  airport: true,
  hospital: true,
  grocery: false,
  city: true,
  theater: false,
};

interface ClickedPoint {
  lat: number;
  lng: number;
  satisfies_all?: boolean;
}

export default function App() {
  const [enabled, setEnabled] = useState<Record<Category, boolean>>(DEFAULT_ENABLED);
  const [constraints, setConstraints] = useState<Record<Category, DriveTimeConstraint>>(DEFAULT_CONSTRAINTS);
  const [clickedPoint, setClickedPoint] = useState<ClickedPoint | null>(null);

  const { data, loading, error, analyze } = useAnalyzePoint();

  function handleToggle(category: Category) {
    setEnabled((prev) => ({ ...prev, [category]: !prev[category] }));
  }

  function handleConstraintChange(category: Category, constraint: DriveTimeConstraint) {
    setConstraints((prev) => ({ ...prev, [category]: constraint }));
  }

  async function handlePointClick(lat: number, lng: number) {
    setClickedPoint({ lat, lng });

    const activeConstraints = Object.fromEntries(
      CATEGORIES.filter((c) => enabled[c]).map((c) => [c, constraints[c]])
    ) as Partial<Record<Category, DriveTimeConstraint>>;

    await analyze({ lat, lng, constraints: activeConstraints });
  }

  const displayPoint = data
    ? { lat: data.lat, lng: data.lng, satisfies_all: data.satisfies_all }
    : clickedPoint;

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="sidebar-header">
          <h1>Remote Land Finder</h1>
          <p>Click anywhere on the map to analyze a location.</p>
        </div>

        <div className="sidebar-body">
          <ConstraintPanel
            enabled={enabled}
            constraints={constraints}
            onToggle={handleToggle}
            onConstraintChange={handleConstraintChange}
          />

          {error && <div className="error-banner">{error}</div>}

          {(loading || data) && (
            <div className="results-section">
              <h2>Results</h2>
              {loading ? (
                <div className="loading-indicator">Analyzing...</div>
              ) : data ? (
                <ResultsPanel result={data} loading={loading} />
              ) : null}
            </div>
          )}
        </div>
      </aside>

      <main className="map-container">
        <MapView
          onPointClick={handlePointClick}
          clickedPoint={displayPoint}
          loading={loading}
        />
      </main>
    </div>
  );
}
