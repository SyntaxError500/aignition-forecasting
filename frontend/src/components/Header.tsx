import { exportCsvUrl } from "../lib/api";
import { longDate } from "../lib/format";
import type { Budgets, Meta } from "../types";

interface Props {
  meta: Meta | null;
  horizon: number;
  budgets: Budgets;
  onRerun: () => void;
}

export default function Header({ meta, horizon, budgets, onRerun }: Props) {
  return (
    <header className="header">
      <div>
        <h1>Revenue forecast</h1>
        <div className="sub">
          Google · Meta · Microsoft
          {meta ? ` — data through ${longDate(meta.last_data_date)}` : ""}
        </div>
      </div>
      <div style={{ display: "flex", gap: 10 }}>
        <a className="btn-ghost" style={{ display: "inline-block" }} href={exportCsvUrl(horizon, budgets)}>
          Export CSV
        </a>
        <button className="btn-primary" onClick={onRerun}>
          Re-run forecast
        </button>
      </div>
    </header>
  );
}
