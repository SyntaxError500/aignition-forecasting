import type {
  Allocation, Anomalies, Budgets, Forecast, Meta, Narrative, Simulator,
} from "../types";

async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    throw new Error(`${init?.method ?? "GET"} ${url} failed: ${res.status}`);
  }
  return res.json() as Promise<T>;
}

const json = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const getMeta = () => request<Meta>("/api/meta");

export const postForecast = (horizon: number, budgets: Budgets) =>
  request<Forecast>("/api/forecast", json({ horizon, budgets }));

export const getCurves = (horizon: number) =>
  request<Simulator>(`/api/response-curves?horizon=${horizon}`);

export const getAllocation = (horizon: number) =>
  request<Allocation>(`/api/allocation?horizon=${horizon}`);

export const getAnomalies = () => request<Anomalies>("/api/anomalies");

export const postNarrative = (horizon: number, budgets: Budgets) =>
  request<Narrative>("/api/narrative", json({ horizon, budgets }));

export function exportCsvUrl(horizon: number, budgets: Budgets): string {
  const params = new URLSearchParams({ horizon: String(horizon) });
  for (const [ch, v] of Object.entries(budgets)) params.set(ch, String(Math.round(v)));
  return `/api/forecast/export?${params.toString()}`;
}
