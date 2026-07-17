import WeeklyRoasChart from "../components/charts/WeeklyRoasChart";
import { useCachedFetch } from "../hooks/useCachedFetch";
import { getAnomalies } from "../lib/api";
import { channelColor, channelLabel, channelShort, roas, shortDate } from "../lib/format";

export default function AnomaliesTab() {
  const { data, error } = useCachedFetch("anomalies", getAnomalies);

  if (error) return <div className="card">Could not load anomalies: {error}</div>;
  if (!data) {
    return (
      <>
        <div className="skeleton" style={{ height: 92 }} />
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
          <div className="skeleton" style={{ height: 240 }} />
          <div className="skeleton" style={{ height: 240 }} />
        </div>
      </>
    );
  }

  const worst = data.regime_shifts.length
    ? data.regime_shifts.reduce((a, b) =>
        Math.abs(a.change_pct) > Math.abs(b.change_pct) ? a : b)
    : null;
  const recentAnomalies = [...data.weekly_anomalies].reverse().slice(0, 8);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 24 }}>
      {worst && (
        <div className="alert">
          <div className="dot" />
          <div>
            <div className="alert-title">
              {channelLabel(worst.channel)} ROAS has shifted materially
            </div>
            <p className="alert-body">
              ROAS over the last four weeks averaged {roas(worst.recent_roas)}{" "}
              against a long-run {roas(worst.historical_roas)} — a{" "}
              {Math.abs(worst.change_pct).toFixed(0)}% decline sustained across the
              full window, not a single bad week. The forecast already reflects the
              lower efficiency; the suggested allocation moves budget away until
              performance recovers.
            </p>
          </div>
        </div>
      )}

      <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
        <div className="card">
          <div className="card-title" style={{ marginBottom: 14 }}>
            ROAS shift by channel · recent weeks vs. history
          </div>
          <table className="data">
            <thead>
              <tr>
                <th>Channel</th>
                <th className="num">Prior ROAS</th>
                <th className="num">Recent ROAS</th>
                <th className="num">Shift</th>
                <th className="num">Status</th>
              </tr>
            </thead>
            <tbody>
              {data.regime_shifts.map((s) => (
                <tr key={s.channel} className="highlight">
                  <td className="txt" style={{ color: channelColor(s.channel), fontWeight: 600 }}>
                    {channelShort(s.channel)}
                  </td>
                  <td className="num">{roas(s.historical_roas)}</td>
                  <td className="num" style={{ fontWeight: 600 }}>{roas(s.recent_roas)}</td>
                  <td className="num" style={{ color: "var(--accent)", fontWeight: 600 }}>
                    {s.change_pct.toFixed(1)}%
                  </td>
                  <td className="num txt" style={{ color: "var(--accent)", fontWeight: 600 }}>
                    Shifted
                  </td>
                </tr>
              ))}
              {["google", "meta", "microsoft"]
                .filter((ch) => !data.regime_shifts.some((s) => s.channel === ch))
                .map((ch) => (
                  <tr key={ch}>
                    <td className="txt" style={{ color: channelColor(ch) }}>{channelShort(ch)}</td>
                    <td className="num" colSpan={2} style={{ color: "var(--text-2)" }}>—</td>
                    <td className="num" style={{ color: "var(--text-2)" }}>within normal range</td>
                    <td className="num txt pos">Stable</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>

        <div className="card">
          <div className="card-title" style={{ marginBottom: 14 }}>
            Unusual weeks · ROAS far from recent average
          </div>
          <table className="data">
            <thead>
              <tr>
                <th>Week of</th>
                <th>Channel</th>
                <th className="num">ROAS</th>
                <th className="num">Expected</th>
                <th className="num">Deviation</th>
              </tr>
            </thead>
            <tbody>
              {recentAnomalies.map((a, i) => (
                <tr key={i}>
                  <td>{shortDate(a.week_start)}</td>
                  <td className="txt" style={{ color: channelColor(a.channel) }}>
                    {channelShort(a.channel)}
                  </td>
                  <td className="num">{roas(a.actual_roas)}</td>
                  <td className="num" style={{ color: "var(--text-2)" }}>{roas(a.expected_roas)}</td>
                  <td className={`num ${a.direction === "below" ? "" : "pos"}`}
                      style={a.direction === "below" ? { color: "var(--accent)" } : undefined}>
                    {a.direction === "below" ? "−" : "+"}{Math.abs(a.deviation_sigma).toFixed(1)}σ
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
          <p style={{ margin: "14px 0 0", fontSize: 11.5, lineHeight: 1.5, color: "var(--muted)" }}>
            Weeks flagged when ROAS deviates more than 1.5σ from that channel's
            trailing average.
          </p>
        </div>
      </div>

      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
          <div className="card-title">Weekly ROAS · last 12 weeks</div>
          <div className="legend">
            {["google", "meta", "microsoft"].map((ch) => (
              <span className="item" key={ch}>
                <span className="swatch" style={{ background: channelColor(ch) }} />
                {channelShort(ch)}
              </span>
            ))}
          </div>
        </div>
        <WeeklyRoasChart points={data.weekly_roas} anomalies={data.weekly_anomalies} />
      </div>
    </div>
  );
}
