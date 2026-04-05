import type { Category, DriveTimeConstraint } from "../../types";
import { CATEGORY_LABELS, CATEGORY_COLORS } from "../../types";

interface Props {
  enabled: Record<Category, boolean>;
  constraints: Record<Category, DriveTimeConstraint>;
  onToggle: (category: Category) => void;
  onConstraintChange: (category: Category, constraint: DriveTimeConstraint) => void;
}

const CATEGORIES: Category[] = ["airport", "hospital", "grocery", "city", "theater"];
const MAX_SLIDER = 300; // minutes

export function ConstraintPanel({ enabled, constraints, onToggle, onConstraintChange }: Props) {
  return (
    <div className="constraint-panel">
      <h2>Drive-Time Rules</h2>
      <p className="subtitle">
        Set min/max drive times for each category. Areas satisfying <em>all</em> enabled rules will be highlighted.
      </p>
      {CATEGORIES.map((cat) => {
        const c = constraints[cat];
        const isEnabled = enabled[cat];
        const color = CATEGORY_COLORS[cat];

        return (
          <div key={cat} className={`category-card ${isEnabled ? "enabled" : "disabled"}`}>
            <div className="category-header">
              <label className="toggle-label">
                <input
                  type="checkbox"
                  checked={isEnabled}
                  onChange={() => onToggle(cat)}
                />
                <span className="category-dot" style={{ background: color }} />
                <span className="category-name">{CATEGORY_LABELS[cat]}</span>
              </label>
            </div>

            {isEnabled && (
              <div className="sliders">
                <SliderRow
                  label="At least"
                  value={c.min_minutes}
                  max={MAX_SLIDER}
                  color={color}
                  onChange={(v) => onConstraintChange(cat, { ...c, min_minutes: v })}
                />
                <SliderRow
                  label="At most"
                  value={c.max_minutes}
                  max={MAX_SLIDER}
                  color={color}
                  onChange={(v) => onConstraintChange(cat, { ...c, max_minutes: v })}
                />
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

interface SliderRowProps {
  label: string;
  value: number | null;
  max: number;
  color: string;
  onChange: (value: number | null) => void;
}

function SliderRow({ label, value, max, color, onChange }: SliderRowProps) {
  const active = value !== null;

  return (
    <div className="slider-row">
      <label className="slider-toggle">
        <input
          type="checkbox"
          checked={active}
          onChange={(e) => onChange(e.target.checked ? 60 : null)}
        />
        <span>{label}</span>
      </label>
      {active && (
        <div className="slider-control">
          <input
            type="range"
            min={0}
            max={max}
            step={5}
            value={value ?? 60}
            style={{ accentColor: color }}
            onChange={(e) => onChange(Number(e.target.value))}
          />
          <span className="slider-value">{value} min</span>
        </div>
      )}
    </div>
  );
}
