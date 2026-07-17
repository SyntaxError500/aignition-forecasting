interface Props {
  label: string;
  value: string;
  sub?: string;
  highlight?: boolean;
  accentValue?: boolean;
}

export default function MetricCard({ label, value, sub, highlight, accentValue }: Props) {
  return (
    <div className={`metric${highlight ? " highlight" : ""}`}>
      <div className="metric-label">{label}</div>
      <div className={`metric-value${accentValue ? " accent" : ""}`}>{value}</div>
      {sub && <div className="metric-sub">{sub}</div>}
    </div>
  );
}
