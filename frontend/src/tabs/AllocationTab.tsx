import MetricCard from "../components/MetricCard";
import { useCachedFetch } from "../hooks/useCachedFetch";
import { budgetKey, postAllocation } from "../lib/api";
import { channelColor, channelLabel, money, pct } from "../lib/format";
import type { Budgets } from "../types";

export default function AllocationTab({ horizon, budgets }: { horizon: number; budgets: Budgets }) {
  const { data, error } = useCachedFetch(
    `allocation-${horizon}-${budgetKey(budgets)}`,
    () => postAllocation(horizon, budgets),
  );

  if (error) return <div className="card">Could not load the allocation: {error}</div>;
  if (!data) {
    return (
      <>
        <div className="metric-grid-3">
          {[0, 1, 2].map((i) => <div key={i} className="skeleton" style={{ height: 104 }} />)}
        </div>
        <div className="skeleton" style={{ height: 260 }} />
      </>
    );
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
      <div className="metric-grid-3">
        <MetricCard label="Revenue at current split" value={money(data.current_revenue_p50)} />
        <MetricCard label="Revenue at suggested split" value={money(data.optimal_revenue_p50)} />
        <MetricCard
          label="Difference · same total spend"
          value={`+${money(data.lift_abs)}`}
          sub={`${pct(data.lift_pct)} projected revenue`}
          highlight
          accentValue
        />
      </div>

      <div className="card">
        <div className="card-title" style={{ marginBottom: 14 }}>Current vs. suggested budget</div>
        <table className="data">
          <thead>
            <tr>
              <th>Channel</th>
              <th className="num">Current budget</th>
              <th className="num">Suggested budget</th>
              <th className="num">Change</th>
              <th>Rationale</th>
            </tr>
          </thead>
          <tbody>
            {data.channels.map((c) => (
              <tr key={c.channel}>
                <td className="txt">
                  <span style={{ display: "flex", alignItems: "center", gap: 8 }}>
                    <span className="chip" style={{ background: channelColor(c.channel) }} />
                    {channelLabel(c.channel)}
                  </span>
                </td>
                <td className="num">{money(c.current)}</td>
                <td className="num">{money(c.suggested)}</td>
                <td className={`num ${c.change_pct >= 0 ? "pos" : "neg"}`}>
                  {pct(c.change_pct, 0)}{c.at_guardrail ? " (capped)" : ""}
                </td>
                <td className="txt" style={{ color: "var(--text-2)", fontSize: 12 }}>
                  {c.rationale}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="card" style={{ padding: "18px 24px" }}>
        <div style={{ fontSize: 13, fontWeight: 600, marginBottom: 6 }}>
          About the ±40% guardrails
        </div>
        <p style={{ margin: 0, fontSize: 12.5, lineHeight: 1.6, color: "var(--text-2)", maxWidth: 900 }}>
          Suggested changes are capped at ±40% of each channel's current budget.
          Response curves are only reliable near spend levels we have actually
          observed, and abrupt budget swings destabilize platform bidding
          algorithms. A {pct(data.lift_pct)} lift may look modest — but it comes
          from the same total spend, compounds monthly, and carries no additional
          risk. Small, repeatable reallocations are how this tool is meant to be
          used.
        </p>
      </div>
    </div>
  );
}
