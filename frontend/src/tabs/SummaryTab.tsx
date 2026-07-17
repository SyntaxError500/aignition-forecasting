import { useEffect, useRef, useState } from "react";
import { postNarrative } from "../lib/api";
import type { Budgets, Narrative } from "../types";

const STAGES = [
  "Reading the current forecast…",
  "Comparing channel trends…",
  "Checking anomalies and guardrails…",
  "Drafting the summary…",
];
const STAGE_INTERVAL_MS = 2500;

type Phase = "idle" | "loading" | "done" | "error";

export default function SummaryTab({ horizon, budgets }: { horizon: number; budgets: Budgets }) {
  const [phase, setPhase] = useState<Phase>("idle");
  const [stage, setStage] = useState(STAGES[0]);
  const [result, setResult] = useState<Narrative | null>(null);
  const [error, setError] = useState<string | null>(null);
  const timers = useRef<number[]>([]);

  useEffect(() => () => timers.current.forEach(window.clearTimeout), []);

  const generate = () => {
    timers.current.forEach(window.clearTimeout);
    setPhase("loading");
    setStage(STAGES[0]);
    timers.current = STAGES.slice(1).map((s, i) =>
      window.setTimeout(() => setStage(s), (i + 1) * STAGE_INTERVAL_MS),
    );
    postNarrative(horizon, budgets)
      .then((n) => {
        setResult(n);
        setPhase("done");
      })
      .catch((e) => {
        setError(String(e));
        setPhase("error");
      })
      .finally(() => timers.current.forEach(window.clearTimeout));
  };

  return (
    <div style={{ maxWidth: 820, display: "flex", flexDirection: "column", gap: 20 }}>
      <div className="card" style={{ padding: "24px 28px" }}>
        <div style={{ fontSize: 15, fontWeight: 600 }}>Plain-language summary</div>
        <p style={{ margin: "6px 0 0", fontSize: 12.5, lineHeight: 1.6, color: "var(--text-2)" }}>
          Generates a written recap of the current forecast, budget suggestions,
          and risks — suitable for pasting into an email or weekly report. Takes
          about ten seconds.
        </p>
        <div style={{ marginTop: 18, display: "flex", alignItems: "center", gap: 14 }}>
          {phase === "loading" ? (
            <>
              <button className="btn-primary" disabled>Working…</button>
              <span className="stage">
                <span className="dot" />
                {stage}
              </span>
            </>
          ) : phase === "done" ? (
            <button className="btn-ghost" onClick={generate}>Regenerate</button>
          ) : (
            <button className="btn-primary" onClick={generate}>Generate summary</button>
          )}
          {phase === "error" && (
            <span style={{ fontSize: 12.5, color: "var(--neg)" }}>
              Generation failed: {error}
            </span>
          )}
        </div>
      </div>

      {phase === "done" && result && (
        <div className="card" style={{ padding: "24px 28px" }}>
          <p className="summary-text">{result.text}</p>
          <div className="summary-footer">
            <span>Provider: {result.provider}</span>
            <span className="mono">Generated {result.generated_at}</span>
          </div>
        </div>
      )}
    </div>
  );
}
