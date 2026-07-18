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
    <nav className="flex gap-0.5 border-b border-dline px-8">
      {TABS.map((t) => (
        <button
          key={t.key}
          className={`-mb-px cursor-pointer border-0 border-b-2 bg-transparent px-4 py-3.5 text-[13px] ${
            t.key === active
              ? "border-amber font-semibold text-dtext"
              : "border-transparent font-medium text-dtab"
          }`}
          onClick={() => onChange(t.key)}
        >
          {t.label}
        </button>
      ))}
    </nav>
  );
}
