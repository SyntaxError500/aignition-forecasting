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

/** Pill-style segmented tab bar (per the dashboard design). */
export default function TabNav({ active, onChange }: Props) {
  return (
    <nav className="mx-8 mt-4 flex w-fit gap-1 rounded-full border border-dline bg-[#f3ecdd] p-1">
      {TABS.map((t) => (
        <button
          key={t.key}
          className={`cursor-pointer rounded-full border-0 px-4.5 py-2.5 text-[13px] transition-colors duration-150 ${
            t.key === active
              ? "bg-dtext font-semibold text-dcard"
              : "bg-transparent font-medium text-dtext2 hover:text-dtext"
          }`}
          onClick={() => onChange(t.key)}
        >
          {t.label}
        </button>
      ))}
    </nav>
  );
}
