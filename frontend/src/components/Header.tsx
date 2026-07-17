import { exportCsvUrl } from "../lib/api";
import { longDate } from "../lib/format";
import type { Budgets, Meta } from "../types";

interface Props {
  meta: Meta | null;
  horizon: number;
  budgets: Budgets;
  sidebarOpen: boolean;
  onToggleSidebar: () => void;
  onRerun: () => void;
}

export default function Header({ meta, horizon, budgets, sidebarOpen, onToggleSidebar, onRerun }: Props) {
  return (
    <header className="header">
      <div style={{ display: "flex", alignItems: "center", gap: 14 }}>
        <button
          className="icon-btn"
          title={sidebarOpen ? "Hide scenario panel" : "Show scenario panel"}
          aria-label={sidebarOpen ? "Hide scenario panel" : "Show scenario panel"}
          onClick={onToggleSidebar}
        >
          <svg width="16" height="16" viewBox="0 0 16 16" fill="none">
            <rect x="1" y="2" width="14" height="12" rx="2" stroke="currentColor" strokeWidth="1.4" />
            <line x1="5.6" y1="2.6" x2="5.6" y2="13.4" stroke="currentColor" strokeWidth="1.4" />
          </svg>
        </button>
        <div>
          <h1>Revenue forecast</h1>
          <div className="sub">
            Google · Meta · Microsoft
            {meta ? ` — data through ${longDate(meta.last_data_date)}` : ""}
          </div>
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
