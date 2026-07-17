import { useCallback, useEffect, useRef, useState } from "react";
import { getMeta, postForecast } from "./lib/api";
import type { Budgets, Forecast, Meta } from "./types";
import Header from "./components/Header";
import Sidebar from "./components/Sidebar";
import TabNav, { TabKey } from "./components/TabNav";
import AllocationTab from "./tabs/AllocationTab";
import AnomaliesTab from "./tabs/AnomaliesTab";
import ForecastTab from "./tabs/ForecastTab";
import SimulatorTab from "./tabs/SimulatorTab";
import SummaryTab from "./tabs/SummaryTab";

const FORECAST_DEBOUNCE_MS = 300;

export default function App() {
  const [meta, setMeta] = useState<Meta | null>(null);
  const [horizon, setHorizon] = useState(30);
  const [budgets, setBudgets] = useState<Budgets>({});
  // Budgets after the debounce settles — what the data tabs actually query with.
  const [settledBudgets, setSettledBudgets] = useState<Budgets>({});
  const [forecast, setForecast] = useState<Forecast | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<TabKey>("forecast");
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const debounceRef = useRef<number>();

  // Bootstrap: meta + default budgets for the initial horizon.
  useEffect(() => {
    getMeta()
      .then((m) => {
        setMeta(m);
        setBudgets({ ...m.default_plans[String(30)] });
      })
      .catch((e) => setError(String(e)));
  }, []);

  const runForecast = useCallback((h: number, b: Budgets) => {
    setLoading(true);
    postForecast(h, b)
      .then((f) => {
        setForecast(f);
        setError(null);
      })
      .catch((e) => setError(String(e)))
      .finally(() => setLoading(false));
  }, []);

  // Refetch (debounced) whenever the scenario changes.
  useEffect(() => {
    if (!meta) return;
    window.clearTimeout(debounceRef.current);
    debounceRef.current = window.setTimeout(() => {
      setSettledBudgets(budgets);
      runForecast(horizon, budgets);
    }, FORECAST_DEBOUNCE_MS);
    return () => window.clearTimeout(debounceRef.current);
  }, [meta, horizon, budgets, runForecast]);

  const changeHorizon = (h: number) => {
    if (!meta) return;
    setHorizon(h);
    setBudgets({ ...meta.default_plans[String(h)] });
  };

  if (error && !meta) {
    return (
      <div style={{ padding: 48, fontFamily: "var(--sans)" }}>
        <h2>Could not reach the forecast API</h2>
        <p style={{ color: "var(--text-2)" }}>{error}</p>
      </div>
    );
  }

  return (
    <div className="shell">
      <Sidebar
        open={sidebarOpen}
        meta={meta}
        horizon={horizon}
        budgets={budgets}
        onHorizonChange={changeHorizon}
        onBudgetChange={(ch, v) => setBudgets((b) => ({ ...b, [ch]: v }))}
      />
      <main className="main">
        <Header
          meta={meta}
          horizon={horizon}
          budgets={budgets}
          sidebarOpen={sidebarOpen}
          onToggleSidebar={() => setSidebarOpen((o) => !o)}
          onRerun={() => runForecast(horizon, budgets)}
        />
        <TabNav active={tab} onChange={setTab} />
        <div className="content">
          {tab === "forecast" && (
            <ForecastTab meta={meta} forecast={forecast} loading={loading} horizon={horizon} />
          )}
          {tab === "simulator" && (
            <SimulatorTab horizon={horizon} budgets={settledBudgets} />
          )}
          {tab === "allocation" && (
            <AllocationTab horizon={horizon} budgets={settledBudgets} />
          )}
          {tab === "anomalies" && <AnomaliesTab />}
          {tab === "summary" && <SummaryTab horizon={horizon} budgets={budgets} />}
        </div>
      </main>
    </div>
  );
}
