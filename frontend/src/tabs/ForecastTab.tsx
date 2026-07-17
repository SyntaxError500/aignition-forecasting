import MetricCard from "../components/MetricCard";
import ChannelBars from "../components/charts/ChannelBars";
import HorizonBandChart from "../components/charts/HorizonBandChart";
import {
  channelColor, channelShort, money, pct, rangeCompact, roas,
} from "../lib/format";
import type { Forecast, Meta } from "../types";

interface Props {
  meta: Meta | null;
  forecast: Forecast | null;
  loading: boolean;
  horizon: number;
}

function Skeleton({ height }: { height: number }) {
  return <div className="skeleton" style={{ height }} />;
}

export default function ForecastTab({ meta, forecast, loading, horizon }: Props) {
  if (!forecast || !meta) {
    return (
      <>
        <div className="metric-grid-4">
          {[0, 1, 2, 3].map((i) => <Skeleton key={i} height={104} />)}
        </div>
        <Skeleton height={360} />
        <Skeleton height={300} />
      </>
    );
  }

  const t = forecast.totals;
  const coverage = Math.round(meta.calibration.inside * 100);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 24, opacity: loading ? 0.6 : 1 }}>
      <div className="metric-grid-4">
        <MetricCard
          label={`Projected revenue · ${horizon} days`}
          value={money(t.revenue_p50)}
          sub={`${pct(t.vs_recent_pace_pct)} vs. recent ${horizon}-day pace`}
        />
        <MetricCard
          label="P10–P90 range"
          value={rangeCompact(t.revenue_p10, t.revenue_p90)}
          sub="80% of outcomes expected inside"
        />
        <MetricCard
          label="Blended ROAS · forecast"
          value={roas(t.roas_p50)}
          sub="Across all three channels"
        />
        <MetricCard
          label="Actual ROAS · last 4 weeks"
          value={roas(t.trailing_roas)}
          sub={`Forecast sits ${Math.abs(t.roas_vs_trailing_pct).toFixed(1)}% ${t.roas_vs_trailing_pct < 0 ? "below" : "above"} actuals`}
        />
      </div>

      <div style={{ display: "grid", gridTemplateColumns: "1fr 380px", gap: 16 }}>
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
            <div className="card-title">Revenue forecast by channel</div>
            <div className="card-sub">Whiskers show P10–P90</div>
          </div>
          <ChannelBars channels={forecast.by_channel} />
        </div>
        <div className="card" style={{ display: "flex", flexDirection: "column" }}>
          <div className="card-title">Uncertainty over longer horizons</div>
          <div className="card-sub">P10–P90 revenue range at each horizon</div>
          <HorizonBandChart bands={meta.horizon_bands} />
          <p style={{ margin: "14px 0 0", fontSize: 11.5, lineHeight: 1.5, color: "var(--text-2)" }}>
            Ranges are back-tested: {coverage}% of actual outcomes landed inside the
            stated P10–P90 band.
          </p>
        </div>
      </div>

      <div className="card">
        <div className="card-title" style={{ marginBottom: 14 }}>Forecast by campaign type</div>
        <table className="data">
          <thead>
            <tr>
              <th>Campaign type</th>
              <th>Channel</th>
              <th className="num">Budget</th>
              <th className="num">Forecast revenue</th>
              <th className="num">P10–P90</th>
              <th className="num">ROAS</th>
            </tr>
          </thead>
          <tbody>
            {forecast.groups.map((g) => (
              <tr key={`${g.channel}-${g.campaign_type}`}>
                <td className="txt">{g.campaign_type}</td>
                <td className="txt" style={{ color: channelColor(g.channel) }}>
                  {channelShort(g.channel)}
                </td>
                <td className="num">{money(g.spend)}</td>
                <td className="num">{money(g.revenue_p50)}</td>
                <td className="num" style={{ color: "var(--text-2)" }}>
                  {rangeCompact(g.revenue_p10, g.revenue_p90)}
                </td>
                <td className="num">{roas(g.roas_p50)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
