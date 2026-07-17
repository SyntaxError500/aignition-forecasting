import { channelColor, channelShort, moneyCompact, rangeCompact } from "../../lib/format";
import type { ChannelForecast } from "../../types";

const PLOT_HEIGHT = 250;

/** Bar chart with P10-P90 whisker per channel, scaled to the tallest P90. */
export default function ChannelBars({ channels }: { channels: ChannelForecast[] }) {
  const scale = Math.max(...channels.map((c) => c.revenue_p90)) * 1.15;
  const pctOf = (v: number) => (v / scale) * 100;

  return (
    <>
      <div
        style={{
          display: "flex", alignItems: "flex-end", gap: 56, height: PLOT_HEIGHT,
          marginTop: 24, padding: "0 32px", borderBottom: "1px solid var(--border-strong)",
        }}
      >
        {channels.map((c) => (
          <div
            key={c.channel}
            style={{ flex: 1, position: "relative", height: "100%" }}
          >
            <div
              style={{
                position: "absolute", bottom: 0, left: "50%", transform: "translateX(-50%)",
                width: 64, height: `${pctOf(c.revenue_p50)}%`,
                background: channelColor(c.channel), borderRadius: "5px 5px 0 0", opacity: 0.9,
              }}
            />
            {/* whisker: vertical line P10 -> P90 with caps */}
            <div
              style={{
                position: "absolute", left: "50%", transform: "translateX(-50%)",
                bottom: `${pctOf(c.revenue_p10)}%`,
                height: `${pctOf(c.revenue_p90) - pctOf(c.revenue_p10)}%`,
                width: 2, background: "var(--text)",
              }}
            />
            {[c.revenue_p10, c.revenue_p90].map((v, i) => (
              <div
                key={i}
                style={{
                  position: "absolute", left: "50%", transform: "translateX(-50%)",
                  bottom: `${pctOf(v)}%`, width: 14, height: 2, background: "var(--text)",
                }}
              />
            ))}
            <div
              style={{
                position: "absolute", left: "50%", transform: "translateX(-50%)",
                bottom: `calc(${pctOf(c.revenue_p90)}% + 8px)`,
                font: "600 13px var(--mono)", whiteSpace: "nowrap",
              }}
            >
              {moneyCompact(c.revenue_p50)}
            </div>
          </div>
        ))}
      </div>
      <div style={{ display: "flex", gap: 56, padding: "0 32px", marginTop: 10 }}>
        {channels.map((c) => (
          <div key={c.channel} style={{ flex: 1, textAlign: "center" }}>
            <div style={{ fontSize: 12.5, fontWeight: 500 }}>{channelShort(c.channel)}</div>
            <div style={{ font: "11px var(--mono)", color: "var(--muted)" }}>
              {rangeCompact(c.revenue_p10, c.revenue_p90)}
            </div>
          </div>
        ))}
      </div>
    </>
  );
}
