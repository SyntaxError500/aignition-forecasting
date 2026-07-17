import { channelColor, channelLabel, money, moneyCompact } from "../lib/format";
import type { Budgets, Meta } from "../types";

const SLIDER_MIN_MULT = 0.5;
const SLIDER_MAX_MULT = 2.0;

interface Props {
  open: boolean;
  meta: Meta | null;
  horizon: number;
  budgets: Budgets;
  onHorizonChange: (h: number) => void;
  onBudgetChange: (channel: string, value: number) => void;
}

export default function Sidebar({ open, meta, horizon, budgets, onHorizonChange, onBudgetChange }: Props) {
  const defaults = meta?.default_plans[String(horizon)] ?? {};
  const total = Object.values(budgets).reduce((a, b) => a + b, 0);

  return (
    <aside className={`sidebar${open ? "" : " closed"}`}>
      <div className="side-inner">
      <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
        <div
          style={{
            width: 28, height: 28, borderRadius: 7, background: "var(--accent)",
            display: "flex", alignItems: "center", justifyContent: "center",
            color: "var(--bg)", fontWeight: 700, fontSize: 14,
          }}
        >
          A
        </div>
        <div>
          <div style={{ fontSize: 15, fontWeight: 600, letterSpacing: "-0.01em" }}>AIgnition</div>
          <div style={{ fontSize: 11, color: "var(--muted)" }}>Forecasting · v3.0</div>
        </div>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
        <div className="side-label">Forecast horizon</div>
        <div className="segmented">
          {(meta?.horizons ?? [30, 60, 90]).map((h) => (
            <button
              key={h}
              className={h === horizon ? "active" : ""}
              onClick={() => onHorizonChange(h)}
            >
              {h === horizon ? `${h} days` : h}
            </button>
          ))}
        </div>
      </div>

      <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
        <div className="side-label">Channel budgets · {horizon} days</div>
        {Object.keys(defaults).map((ch) => {
          const base = defaults[ch];
          const min = Math.round(base * SLIDER_MIN_MULT);
          const max = Math.round(base * SLIDER_MAX_MULT);
          const value = Math.round(budgets[ch] ?? base);
          return (
            <div className="slider-row" key={ch}>
              <div className="slider-head">
                <span className="slider-name">
                  <span className="chip" style={{ background: channelColor(ch) }} />
                  {channelLabel(ch)}
                </span>
                <span className="slider-value">{money(value)}</span>
              </div>
              <input
                type="range"
                min={min}
                max={max}
                value={value}
                step={Math.max(Math.round(base * 0.05), 1)}
                style={{ accentColor: channelColor(ch) } as React.CSSProperties}
                onChange={(e) => onBudgetChange(ch, Number(e.target.value))}
              />
              <div className="slider-minmax">
                <span>{moneyCompact(min)}</span>
                <span>{moneyCompact(max)}</span>
              </div>
            </div>
          );
        })}
        <div className="side-total">
          <span style={{ fontSize: 12, color: "var(--text-2)" }}>Total budget</span>
          <span style={{ font: "600 14px var(--mono)" }}>{money(total)}</span>
        </div>
        <p className="side-help">
          Defaults reflect each channel's spend pacing over the last four weeks.
          Move a slider to re-run the forecast.
        </p>
      </div>
      </div>
    </aside>
  );
}
