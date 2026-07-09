"""Forecast generation: features + model bundle -> predictions.csv.

CLI:
    python -m src.predict --features ./output/features.parquet \
                          --model ./pickle/model.pkl \
                          --output ./output/predictions.csv

Scoring path: NO network access, no interactivity. Horizons are relative to
the last date present in the data — never a hardcoded calendar date.

The forecast machinery (forecast_groups / derive_budget_plan) is also reused
by src/budget_sim.py for scenario simulation and optimization.
"""

import argparse
import os
import pickle

import numpy as np
import pandas as pd

from src import schema
from src.generate_features import calendar_features, encode
from src.train import enforce_monotonic


def load_bundle(model_path: str) -> dict:
    with open(model_path, "rb") as f:
        return pickle.load(f)


def weeks_ahead(horizon_days: int) -> int:
    return max(1, round(horizon_days / 7))


def _group_seeds(feats: pd.DataFrame) -> dict:
    """Per (channel, campaign_type): lag/rolling seed values from the last
    observed weeks. Held constant across future weeks (documented limitation).
    """
    seeds = {}
    for (ch, ct), g in feats.groupby(["channel", "campaign_type"]):
        g = g.sort_values("week_start")
        tail = g.tail(schema.ROLL_WEEKS)
        seeds[(ch, ct)] = {
            "revenue_lag_1w": float(g["revenue"].iloc[-1]),
            "revenue_lag_4w": float(g["revenue"].iloc[-4] if len(g) >= 4
                                    else g["revenue"].iloc[0]),
            "spend_lag_1w": float(g["spend"].iloc[-1]),
            "roas_lag_1w": float(g["roas"].iloc[-1]),
            "revenue_roll_4w": float(tail["revenue"].mean()),
            "spend_roll_4w": float(tail["spend"].mean()),
            "roas_roll_4w": float(tail["roas"].mean()),
            "last_week_start": g["week_start"].max(),
        }
    return seeds


def _channel_shares(bundle: dict, feats: pd.DataFrame) -> pd.DataFrame:
    """Spend share per campaign_type within channel, restricted to groups
    present in THIS data and renormalized.

    Prefers the bundle's persisted shares (computed on full training history);
    falls back to shares observed in the current data for channels/groups the
    bundle has never seen.
    """
    present = (feats.groupby(["channel", "campaign_type"], as_index=False)["spend"]
                    .sum().rename(columns={"spend": "observed_spend"}))
    share = present.merge(bundle["spend_share"], on=["channel", "campaign_type"],
                          how="left")

    # Groups unknown to the bundle: use their observed share within channel.
    obs_totals = present.groupby("channel")["observed_spend"].transform("sum")
    observed_share = present["observed_spend"] / obs_totals
    share["share"] = share["share"].fillna(observed_share)

    # Renormalize within channel over the groups actually present.
    totals = share.groupby("channel")["share"].transform("sum")
    share["share"] = np.where(totals > 0, share["share"] / totals, 0.0)
    return share[["channel", "campaign_type", "share"]]


def derive_budget_plan(feats: pd.DataFrame, horizon_days: int) -> dict:
    """Default budget: continue current pacing. Channel weekly spend averaged
    over the trailing 4 observed weeks, times the number of forecast weeks.
    """
    n_weeks = weeks_ahead(horizon_days)
    plan = {}
    for ch, g in feats.groupby("channel"):
        wk = g.groupby("week_start")["spend"].sum().sort_index()
        plan[ch] = float(wk.tail(schema.ROLL_WEEKS).mean()) * n_weeks
    return plan


def forecast_groups(bundle: dict, feats: pd.DataFrame, horizon_days: int,
                    budget_plan: dict | None = None) -> pd.DataFrame:
    """Forecast per (channel, campaign_type) over the horizon.

    Returns one row per group with total spend, revenue_p10/50/90 and
    period roas_p10/50/90.
    """
    n_weeks = weeks_ahead(horizon_days)
    if budget_plan is None:
        budget_plan = derive_budget_plan(feats, horizon_days)

    seeds = _group_seeds(feats)
    shares = _channel_shares(bundle, feats)

    rows, keys = [], []
    for _, s in shares.iterrows():
        ch, ct, share = s["channel"], s["campaign_type"], float(s["share"])
        if share <= 0 or (ch, ct) not in seeds or ch not in budget_plan:
            continue  # skip types with zero share — see docs/methodology.md
        week_spend = budget_plan[ch] * share / n_weeks
        if week_spend <= 0:
            continue
        seed = seeds[(ch, ct)]
        for w in range(1, n_weeks + 1):
            ws = seed["last_week_start"] + pd.Timedelta(weeks=w)
            row = {
                "spend": week_spend,
                "revenue_lag_1w": seed["revenue_lag_1w"],
                "revenue_lag_4w": seed["revenue_lag_4w"],
                "spend_lag_1w": seed["spend_lag_1w"],
                "roas_lag_1w": seed["roas_lag_1w"],
                "revenue_roll_4w": seed["revenue_roll_4w"],
                "spend_roll_4w": seed["spend_roll_4w"],
                "roas_roll_4w": seed["roas_roll_4w"],
                **calendar_features(ws),
            }
            rows.append(row)
            keys.append((ch, ct))

    if not rows:
        raise ValueError("No forecastable groups — check data volume and spend shares")

    X = pd.DataFrame(rows)
    key_df = pd.DataFrame(keys, columns=["channel", "campaign_type"])
    X["channel_code"] = encode(key_df["channel"], bundle["channel_enc"])
    X["camptype_code"] = encode(key_df["campaign_type"], bundle["camptype_enc"])
    X = X[bundle["feature_cols"]]

    corr = bundle["conformal_correction"]
    p10 = bundle["p10"].predict(X) - corr
    p50 = bundle["p50"].predict(X)
    p90 = bundle["p90"].predict(X) + corr
    p10, p50, p90 = enforce_monotonic(p10, p50, p90)

    weekly = key_df.copy()
    weekly["spend"] = X["spend"].values
    for q, arr in (("p10", p10), ("p50", p50), ("p90", p90)):
        weekly[f"revenue_{q}"] = weekly["spend"] * arr

    out = (weekly.groupby(["channel", "campaign_type"], as_index=False)
                 [["spend", "revenue_p10", "revenue_p50", "revenue_p90"]].sum())
    for q in ("p10", "p50", "p90"):
        out[f"roas_{q}"] = out[f"revenue_{q}"] / out["spend"]
    out["horizon_days"] = horizon_days
    return out


def _rollup(groups: pd.DataFrame, by: list) -> pd.DataFrame:
    agg = groups.groupby(by, as_index=False)[
        ["spend", "revenue_p10", "revenue_p50", "revenue_p90"]].sum()
    for q in ("p10", "p50", "p90"):
        agg[f"roas_{q}"] = agg[f"revenue_{q}"] / agg["spend"]
    return agg


def build_predictions(bundle: dict, feats: pd.DataFrame) -> pd.DataFrame:
    """All horizons x all granularities, in the OUTPUT_COLUMNS schema."""
    frames = []
    for horizon in schema.HORIZONS_DAYS:
        groups = forecast_groups(bundle, feats, horizon)

        total = _rollup(groups, ["horizon_days"])
        total["channel"] = schema.AGGREGATE_LABEL
        total["campaign_type"] = schema.AGGREGATE_LABEL

        channels = _rollup(groups, ["horizon_days", "channel"])
        channels["campaign_type"] = schema.AGGREGATE_LABEL

        frames += [total, channels, groups]
        print(f"[predict] {horizon}d: revenue P10 ${total['revenue_p10'].iloc[0]:,.0f} | "
              f"P50 ${total['revenue_p50'].iloc[0]:,.0f} | "
              f"P90 ${total['revenue_p90'].iloc[0]:,.0f} | "
              f"blended ROAS P50 {total['roas_p50'].iloc[0]:.2f}x")

    preds = pd.concat(frames, ignore_index=True)
    preds = preds[schema.OUTPUT_COLUMNS]
    for col in schema.OUTPUT_COLUMNS[3:]:
        preds[col] = preds[col].round(4)
    return preds


def main():
    ap = argparse.ArgumentParser(description="Generate predictions.csv")
    ap.add_argument("--features", default="./output/features.parquet")
    ap.add_argument("--model", default="./pickle/model.pkl")
    ap.add_argument("--output", default="./output/predictions.csv")
    args = ap.parse_args()

    bundle = load_bundle(args.model)
    feats = pd.read_parquet(args.features)

    preds = build_predictions(bundle, feats)
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    preds.to_csv(args.output, index=False)  # fresh write, never append
    print(f"[predict] wrote {len(preds)} rows -> {args.output}")


if __name__ == "__main__":
    main()
