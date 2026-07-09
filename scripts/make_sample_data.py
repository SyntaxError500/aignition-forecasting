"""Generate SYNTHETIC sample data matching the exact hackathon CSV schemas.

⚠ DEV TOOLING ONLY — not part of the scoring pipeline.

The committed data/ folder must contain a small sample the grader will
OVERWRITE with held-out data. This script produces three CSVs with the exact
verified filenames and columns, plus realistic structure:
  - Google spend in MICROS, revenue in metrics_conversions_value
  - Meta `conversion` column = revenue (not a count)
  - seasonality (yearly + BFCM), heteroscedastic noise, zero-spend days,
    a few ROAS>50 tracking errors, a Meta coverage gap,
    a Microsoft ROAS collapse in recent months (the demo storyline),
    and a 7-week microsoft/demand_gen group (exercises the sparse-group drop)

Usage: python scripts/make_sample_data.py [--out ./data]

REPLACE THIS DATA with the real hackathon dataset and re-run src/train.py
before submitting.
"""

import argparse
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

DATE_START, DATE_END = "2024-01-01", "2026-06-05"
AOV = 120.0
RNG = np.random.default_rng(42)

# name, campaign_type hint, base daily spend, base ROAS, start, end
GOOGLE = [
    ("Search_TM_Campaign_01", 380, 4.6, None, None),
    ("Search_TM_Campaign_02", 140, 4.4, None, None),
    ("Search_NTM_Campaign_03", 60, 2.6, None, None),
    ("Pmax_NTM_Campaign_05", 1250, 4.7, None, None),
    ("Pmax_NTM_Campaign_06", 620, 4.5, None, None),
    ("Shopping_NTM_Campaign_01", 300, 4.4, None, None),
    ("Display_Campaign_01", 12, 0.05, None, None),
    ("Video_Campaign_01", 25, 0.10, None, None),
    ("Demand Gen_NTM_Campaign_01", 25, 2.0, "2025-09-01", None),
]
META = [
    ("Prospecting_DPA_Campaign_01", 110, 6.0, None, None),
    ("Prospecting_DPA_Campaign_02", 75, 6.5, None, None),
    ("Remarketing_Brand_Campaign_01", 170, 8.5, None, None),
    ("Generic_Campaign_01", 15, 0.43, None, None),
]
BING = [
    ("Search_TM_Campaign_01", 95, 4.2, None, None),
    ("Pmax_NTM_Campaign_01", 22, 3.2, None, None),
    ("Search_NTM_Campaign_02", 6, 2.0, None, None),
    ("Shopping_NTM_Campaign_01", 2, 3.5, None, None),
    ("Demand Gen_NTM_Campaign_01", 8, 2.0, "2026-04-14", "2026-06-01"),
]

META_GAP = (pd.Timestamp("2024-05-23"), pd.Timestamp("2024-09-20"))
BING_COLLAPSE_START = pd.Timestamp("2026-02-15")  # brand ROAS 4.2 -> ~1.1


def seasonal_factor(d: pd.Timestamp) -> float:
    doy = d.dayofyear
    yearly = 1.0 + 0.22 * np.sin(2 * np.pi * (doy - 295) / 365)
    woy = d.isocalendar().week
    bfcm = 1.8 if (d.month == 11 and 47 <= woy <= 48) else 1.0
    return yearly * bfcm


def simulate(campaigns, channel: str) -> pd.DataFrame:
    dates = pd.date_range(DATE_START, DATE_END, freq="D")
    rows = []
    for cid, (name, base_spend, base_roas, start, end) in enumerate(campaigns, 1):
        c_start = pd.Timestamp(start) if start else dates[0]
        c_end = pd.Timestamp(end) if end else dates[-1]
        for d in dates:
            if d < c_start or d > c_end:
                continue
            if channel == "meta" and META_GAP[0] <= d <= META_GAP[1]:
                continue
            if channel == "microsoft" and name == "Shopping_NTM_Campaign_01" \
                    and RNG.random() > 0.30:
                continue  # sporadic tiny campaign

            season = seasonal_factor(d)
            spend = 0.0 if RNG.random() < 0.04 else \
                base_spend * season ** 0.5 * RNG.lognormal(0, 0.25)

            roas = base_roas
            if channel == "microsoft" and name == "Search_TM_Campaign_01" \
                    and d >= BING_COLLAPSE_START:
                roas = 1.1  # the silent efficiency collapse
            roas = roas * season * RNG.lognormal(0, 0.15)

            if spend > 0:
                orders = RNG.poisson(spend * roas / AOV)
                revenue = orders * AOV * RNG.lognormal(0, 0.20)
                if RNG.random() < 0.004:
                    revenue *= 30  # tracking error -> ROAS > 50, capped downstream
            else:
                revenue = 0.0

            clicks = int(spend / 0.8) if spend > 0 else 0
            impressions = int(clicks / 0.03) if clicks else 0
            rows.append((d, cid, name, spend, revenue, clicks, impressions))

    return pd.DataFrame(rows, columns=["date", "cid", "name", "spend", "revenue",
                                       "clicks", "impressions"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="./data")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    g = simulate(GOOGLE, "google")
    google = pd.DataFrame({
        "campaign_id": 1000 + g["cid"],
        "segments_date": g["date"].dt.strftime("%Y-%m-%d"),
        "metrics_clicks": g["clicks"],
        "metrics_conversions": (g["revenue"] / AOV).round(1),
        "metrics_cost_micros": (g["spend"] * 1_000_000).round().astype("int64"),
        "metrics_impressions": g["impressions"],
        "metrics_video_views": np.where(g["name"].str.contains("Video"),
                                        g["impressions"] // 2, 0),
        "metrics_conversions_value": g["revenue"].round(2),
        "campaign_advertising_channel_type": g["name"].map(
            lambda n: "PERFORMANCE_MAX" if "Pmax" in n else
                      "DISPLAY" if "Display" in n else
                      "VIDEO" if "Video" in n else
                      "SHOPPING" if "Shopping" in n else
                      "DEMAND_GEN" if "Demand Gen" in n else "SEARCH"),
        "campaign_budget_amount": 0.0,
        "campaign_name": g["name"],
    })
    google.to_csv(os.path.join(args.out, "google_ads_campaign_stats.csv"),
                  index_label="Unnamed: 0")

    m = simulate(META, "meta")
    meta = pd.DataFrame({
        "campaign_id": 2000 + m["cid"],
        "date_start": m["date"].dt.strftime("%Y-%m-%d"),
        "cpc": np.where(m["clicks"] > 0, m["spend"] / m["clicks"].clip(lower=1), 0).round(3),
        "cpm": np.where(m["impressions"] > 0,
                        1000 * m["spend"] / m["impressions"].clip(lower=1), 0).round(3),
        "ctr": 3.0,
        "reach": (m["impressions"] * 0.7).astype(int),
        "spend": m["spend"].round(2),
        "clicks": m["clicks"],
        "impressions": m["impressions"],
        "conversion": m["revenue"].round(2),  # ⚠ revenue, NOT a count
        "daily_budget": 0.0,
        "campaign_name": m["name"],
    })
    meta.to_csv(os.path.join(args.out, "meta_ads_campaign_stats.csv"),
                index_label="Unnamed: 0")

    b = simulate(BING, "microsoft")
    bing = pd.DataFrame({
        "CampaignId": 3000 + b["cid"],
        "TimePeriod": b["date"].dt.strftime("%Y-%m-%d"),
        "Revenue": b["revenue"].round(2),
        "Spend": b["spend"].round(2),
        "Clicks": b["clicks"],
        "Impressions": b["impressions"],
        "Conversions": (b["revenue"] / AOV).round(1),
        "CampaignType": b["name"].map(
            lambda n: "Performance Max" if "Pmax" in n else
                      "Shopping" if "Shopping" in n else
                      "Audience" if "Demand Gen" in n else "Search"),
        "DailyBudget": 0.0,
        "CampaignName": b["name"],
    })
    bing.to_csv(os.path.join(args.out, "bing_campaign_stats.csv"),
                index_label="Unnamed: 0")

    for f in ("google_ads_campaign_stats.csv", "meta_ads_campaign_stats.csv",
              "bing_campaign_stats.csv"):
        n = sum(1 for _ in open(os.path.join(args.out, f), encoding="utf-8")) - 1
        print(f"[sample-data] {f}: {n:,} rows")


if __name__ == "__main__":
    main()
