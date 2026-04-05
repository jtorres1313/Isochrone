import type { Category, CategoryConstraint } from "../../types";
import { CATEGORY_LABELS, CATEGORY_COLORS, CATEGORY_NUMERIC_LABEL } from "../../types";

interface Props {
  enabled: Record<Category, boolean>;
  constraints: Record<Category, CategoryConstraint>;
  onToggle: (category: Category) => void;
  onConstraintChange: (category: Category, constraint: CategoryConstraint) => void;
}

const CATEGORIES: Category[] = ["airport", "hospital", "grocery", "city", "theater", "park", "peak", "school"];
const MAX_DRIVE_MIN = 300;

// Numeric slider ranges per category
const NUMERIC_RANGES: Partial<Record<Category, { min: number; max: number; step: number; defaultVal: number }>> = {
  airport:  { min: 0,       max: 50_000_000, step: 500_000, defaultVal: 1_000_000 },
  city:     { min: 0,       max: 5_000_000,  step: 1_000,   defaultVal: 10_000 },
  peak:     { min: 0,       max: 14_500,     step: 100,     defaultVal: 5_000 },
};

export function ConstraintPanel({ enabled, constraints, onToggle, onConstraintChange }: Props) {
  return (
    <div className="constraint-panel">
      <h2>Rules</h2>
      <p className="subtitle">
        Enable categories and set constraints. Green zones on the map satisfy <em>all</em> enabled rules.
      </p>
      {CATEGORIES.map((cat) => {
        const c = constraints[cat];
        const isEnabled = enabled[cat];
        const color = CATEGORY_COLORS[cat];
        const numericLabel = CATEGORY_NUMERIC_LABEL[cat];
        const numericRange = NUMERIC_RANGES[cat];

        return (
          <div key={cat} className={`category-card ${isEnabled ? "enabled" : "disabled"}`}>
            <div className="category-header">
              <label className="toggle-label">
                <input type="checkbox" checked={isEnabled} onChange={() => onToggle(cat)} />
                <span className="category-dot" style={{ background: color }} />
                <span className="category-name">{CATEGORY_LABELS[cat]}</span>
              </label>
            </div>

            {isEnabled && (
              <div className="sliders">
                <div className="slider-group-label">Drive time</div>
                <SliderRow
                  label="At least"
                  value={c.min_minutes}
                  max={MAX_DRIVE_MIN}
                  step={5}
                  unit="min"
                  defaultVal={30}
                  color={color}
                  onChange={(v) => onConstraintChange(cat, { ...c, min_minutes: v })}
                />
                <SliderRow
                  label="At most"
                  value={c.max_minutes}
                  max={MAX_DRIVE_MIN}
                  step={5}
                  unit="min"
                  defaultVal={60}
                  color={color}
                  onChange={(v) => onConstraintChange(cat, { ...c, max_minutes: v })}
                />

                {numericLabel && numericRange && (
                  <>
                    <div className="slider-group-label">{numericLabel}</div>
                    <SliderRow
                      label="At least"
                      value={c.min_value ?? null}
                      max={numericRange.max}
                      step={numericRange.step}
                      unit=""
                      defaultVal={numericRange.defaultVal}
                      color={color}
                      format={formatNumeric}
                      onChange={(v) => onConstraintChange(cat, { ...c, min_value: v })}
                    />
                    <SliderRow
                      label="At most"
                      value={c.max_value ?? null}
                      max={numericRange.max}
                      step={numericRange.step}
                      unit=""
                      defaultVal={numericRange.defaultVal}
                      color={color}
                      format={formatNumeric}
                      onChange={(v) => onConstraintChange(cat, { ...c, max_value: v })}
                    />
                  </>
                )}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
}

function formatNumeric(v: number): string {
  if (v >= 1_000_000) return `${(v / 1_000_000).toFixed(1)}M`;
  if (v >= 1_000) return `${(v / 1_000).toFixed(0)}K`;
  return String(v);
}

interface SliderRowProps {
  label: string;
  value: number | null;
  max: number;
  step: number;
  unit: string;
  defaultVal: number;
  color: string;
  format?: (v: number) => string;
  onChange: (value: number | null) => void;
}

function SliderRow({ label, value, max, step, unit, defaultVal, color, format, onChange }: SliderRowProps) {
  const active = value !== null;
  const display = value !== null ? (format ? format(value) : `${value}${unit ? " " + unit : ""}`) : "";

  return (
    <div className="slider-row">
      <label className="slider-toggle">
        <input
          type="checkbox"
          checked={active}
          onChange={(e) => onChange(e.target.checked ? defaultVal : null)}
        />
        <span>{label}</span>
      </label>
      {active && (
        <div className="slider-control">
          <input
            type="range"
            min={0}
            max={max}
            step={step}
            value={value ?? defaultVal}
            style={{ accentColor: color }}
            onChange={(e) => onChange(Number(e.target.value))}
          />
          <span className="slider-value">{display}</span>
        </div>
      )}
    </div>
  );
}
