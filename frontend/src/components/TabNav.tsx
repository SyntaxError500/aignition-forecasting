export type TabKey = "forecast" | "simulator" | "allocation" | "anomalies" | "summary";

const TABS: { key: TabKey; label: string }[] = [
  { key: "forecast", label: "Forecast" },
  { key: "simulator", label: "Budget simulator" },
  { key: "allocation", label: "Suggested allocation" },
  { key: "anomalies", label: "Anomalies & risk" },
  { key: "summary", label: "Written summary" },
];

interface Props {
  active: TabKey;
  onChange: (key: TabKey) => void;
}

export default function TabNav({ active, onChange }: Props) {
  return (
    <nav className="tabs">
      {TABS.map((t) => (
        <button
          key={t.key}
          className={t.key === active ? "active" : ""}
          onClick={() => onChange(t.key)}
        >
          {t.label}
        </button>
      ))}
    </nav>
  );
}
