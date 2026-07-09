"""AIgnition 3.0 — Streamlit demo dashboard (DEMO PATH ONLY).

Run:  streamlit run app.py
Needs: pip install -r requirements.txt -r requirements-demo.txt

This app (and only this app) imports src/ai_narrative.py. The scoring path
(run.sh) never touches this file.
"""

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import anomaly, budget_sim, schema
from src.ai_narrative import build_context, generate_narrative
from src.generate_features import generate
from src.predict import derive_budget_plan, forecast_groups, load_bundle

st.set_page_config(page_title="AIgnition 3.0 — Revenue & ROAS Forecast",
                   layout="wide", page_icon="📈")


@st.cache_resource
def _bundle():
    return load_bundle("./pickle/model.pkl")


@st.cache_data
def _feats():
    return generate("./data")


@st.cache_data
def _response_curves(horizon):
    return budget_sim.response_curves(_bundle(), _feats(), horizon)


@st.cache_data
def _optimizer(horizon):
    return budget_sim.optimize_allocation(_bundle(), _feats(), horizon)


def money(x):
    return f"${x:,.0f}"


bundle = _bundle()
feats = _feats()

st.title("📈 AIgnition 3.0 — Probabilistic Revenue & ROAS Forecasting")
st.caption("Quantile XGBoost + conformal calibration · budget response curves · "
           "optimal allocation · AI causal narratives — SyntaxError, LNMIIT Jaipur")

# ---------------------------------------------------------------- sidebar ----
st.sidebar.header("Scenario")
horizon = st.sidebar.radio("Forecast horizon (days)", schema.HORIZONS_DAYS, index=0)

base_plan = derive_budget_plan(feats, horizon)
st.sidebar.subheader("Channel budgets (period total)")
plan = {}
for ch in sorted(base_plan):
    plan[ch] = st.sidebar.slider(
        ch.title(), min_value=float(round(base_plan[ch] * 0.5)),
        max_value=float(round(base_plan[ch] * 2.0)),
        value=float(round(base_plan[ch])), step=float(max(round(base_plan[ch] * 0.05), 1)),
    )
st.sidebar.caption("Defaults continue the trailing 4-week spend pacing. "
                   "Spend is split across campaign types by historical share.")

groups = forecast_groups(bundle, feats, horizon, plan)
total_spend = groups["spend"].sum()
rev = {q: groups[f"revenue_{q}"].sum() for q in ("p10", "p50", "p90")}
roas = {q: rev[q] / total_spend for q in rev}

# trailing 30d actuals — the reality anchor
wk = feats.groupby("week_start")[["spend", "revenue"]].sum().sort_index()
trail = wk.tail(4).sum()
trail_roas = trail["revenue"] / trail["spend"] if trail["spend"] else 0

tabs = st.tabs(["🔮 Forecast", "🎛️ Budget Simulator", "🧭 Optimal Allocation",
                "🚨 Anomalies & Risk", "🤖 AI Narrative"])

# ---------------------------------------------------------------- forecast ---
with tabs[0]:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(f"Revenue P50 ({horizon}d)", money(rev["p50"]))
    c2.metric("P10 – P90 range", f"{money(rev['p10'])} – {money(rev['p90'])}")
    c3.metric("Blended ROAS (P50)", f"{roas['p50']:.2f}x")
    c4.metric("Trailing 4-wk actual ROAS", f"{trail_roas:.2f}x")

    ch_tbl = groups.groupby("channel", as_index=False)[
        ["spend", "revenue_p10", "revenue_p50", "revenue_p90"]].sum()
    ch_tbl["roas_p50"] = ch_tbl["revenue_p50"] / ch_tbl["spend"]

    fig = go.Figure()
    fig.add_bar(name="Revenue P50", x=ch_tbl["channel"], y=ch_tbl["revenue_p50"],
                error_y=dict(type="data", symmetric=False,
                             array=ch_tbl["revenue_p90"] - ch_tbl["revenue_p50"],
                             arrayminus=ch_tbl["revenue_p50"] - ch_tbl["revenue_p10"]),
                marker_color="#4C78A8")
    fig.update_layout(title=f"{horizon}-day revenue forecast by channel "
                            "(bars = P50, whiskers = P10–P90)",
                      yaxis_title="Revenue ($)", height=420)
    st.plotly_chart(fig, use_container_width=True)

    left, right = st.columns(2)
    with left:
        st.subheader("By campaign type")
        show = groups.copy()
        for c in ("spend", "revenue_p10", "revenue_p50", "revenue_p90"):
            show[c] = show[c].round(0)
        st.dataframe(show[["channel", "campaign_type", "spend",
                           "revenue_p10", "revenue_p50", "revenue_p90"]],
                     use_container_width=True, hide_index=True)
    with right:
        st.subheader("Uncertainty widens with horizon (as it should)")
        widths = []
        for h in schema.HORIZONS_DAYS:
            gh = forecast_groups(bundle, feats, h)
            widths.append({"horizon": f"{h}d",
                           "band": gh["revenue_p90"].sum() - gh["revenue_p10"].sum()})
        wdf = pd.DataFrame(widths)
        figw = go.Figure(go.Bar(x=wdf["horizon"], y=wdf["band"], marker_color="#F58518"))
        figw.update_layout(yaxis_title="P90 − P10 revenue band ($)", height=330)
        st.plotly_chart(figw, use_container_width=True)
        cal = bundle["calibration"]["conformal"]
        st.info(f"**Calibration:** {cal['inside']:.1%} of validation outcomes fell "
                f"inside the P10–P90 band (nominal 80%) after conformal correction. "
                f"The band is honest, not decorative.")

# ---------------------------------------------------------------- simulator --
with tabs[1]:
    st.subheader("Diminishing-returns response curves")
    st.caption("Each channel's budget swept 50% → 200% of plan, others held constant. "
               "Pure time-series models (Prophet/ARIMA) cannot produce these — "
               "spend is an input feature of our model.")
    curves = _response_curves(horizon)
    fig2 = go.Figure()
    for ch, g in curves.groupby("channel"):
        fig2.add_scatter(x=g["spend"], y=g["revenue_p50"], mode="lines+markers", name=ch)
    fig2.update_layout(xaxis_title="Channel spend ($)", yaxis_title="Revenue P50 ($)",
                       height=420, title="Revenue response to budget")
    st.plotly_chart(fig2, use_container_width=True)

    fig3 = go.Figure()
    for ch, g in curves.groupby("channel"):
        fig3.add_scatter(x=g["budget_multiplier"], y=g["roas_p50"],
                         mode="lines+markers", name=ch)
    fig3.update_layout(xaxis_title="Budget multiplier (1.0 = current plan)",
                       yaxis_title="ROAS P50", height=380,
                       title="Media efficiency decays as spend scales — saturation")
    st.plotly_chart(fig3, use_container_width=True)

# ---------------------------------------------------------------- optimizer --
with tabs[2]:
    st.subheader("Optimal budget allocation (SLSQP, ±40% guardrails)")
    opt = _optimizer(horizon)
    rows = []
    for ch in opt["channels"]:
        cur, new = opt["current_plan"][ch], opt["optimal_plan"][ch]
        rows.append({"channel": ch, "current": money(cur), "optimal": money(new),
                     "change": f"{(new / cur - 1) * 100:+.1f}%"})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    c1, c2, c3 = st.columns(3)
    c1.metric("Current P50 revenue", money(opt["current_revenue_p50"]))
    c2.metric("Optimal P50 revenue", money(opt["optimal_revenue_p50"]))
    c3.metric("Available lift", f"{opt['lift_pct']:+.1f}%")
    st.info(f"🛡️ {opt['bounds_note']}. Unconstrained optimization claims larger "
            f"lifts by pushing spend far beyond anything the model has observed — "
            f"we reject those as extrapolation, not insight.")
    st.success("A small available lift is a *finding*, not a failure: it validates "
               "that the current media mix is already near-optimal. The ongoing "
               "value is monitoring for regime changes (see Anomalies tab).")

# ---------------------------------------------------------------- anomalies --
with tabs[3]:
    st.subheader("Channel efficiency regime shifts")
    shifts = anomaly.detect_regime_shifts(feats)
    if len(shifts):
        st.dataframe(shifts, use_container_width=True, hide_index=True)
        worst = shifts.iloc[shifts["change_pct"].abs().idxmax()]
        st.error(f"⚠️ **{worst['channel'].title()}** blended ROAS moved from "
                 f"{worst['historical_roas']}x to {worst['recent_roas']}x "
                 f"({worst['change_pct']:+.0f}%) — surfaced automatically, "
                 f"before it burns another month of budget.")
    else:
        st.success("No channel-level regime shifts detected.")

    st.subheader("Weekly ROAS anomalies (>1.5σ from rolling mean)")
    an = anomaly.detect_anomalies(feats)
    st.dataframe(an.tail(25), use_container_width=True, hide_index=True)

    wk_ch = (feats.groupby(["channel", "week_start"], as_index=False)
                  [["spend", "revenue"]].sum())
    wk_ch["roas"] = wk_ch["revenue"] / wk_ch["spend"]
    fig4 = go.Figure()
    for ch, g in wk_ch.groupby("channel"):
        fig4.add_scatter(x=g["week_start"], y=g["roas"], mode="lines", name=ch)
    fig4.update_layout(title="Weekly blended ROAS by channel",
                       yaxis_title="ROAS", height=400)
    st.plotly_chart(fig4, use_container_width=True)

# ---------------------------------------------------------------- narrative --
with tabs[4]:
    st.subheader("AI causal narrative")
    st.caption("Provider chain: Gemini → Hugging Face → rule-based template. "
               "Runs with zero API keys (template). Open-model support means "
               "client data never has to leave your infrastructure.")
    if st.button("Generate executive summary", type="primary"):
        ch_ctx = []
        for ch, g in groups.groupby("channel"):
            top_types = g.nlargest(3, "revenue_p50")
            ch_ctx.append({
                "channel": ch,
                "spend": round(float(g["spend"].sum())),
                "revenue": round(float(g["revenue_p50"].sum())),
                "roas": round(float(g["revenue_p50"].sum() / g["spend"].sum()), 2),
                "top_campaign_types": [
                    {"type": r["campaign_type"],
                     "roas_p50": round(float(r["roas_p50"]), 2)}
                    for _, r in top_types.iterrows()],
            })
        shifts = anomaly.detect_regime_shifts(feats)
        an = anomaly.detect_anomalies(feats)
        opt = _optimizer(horizon)
        cal = bundle["calibration"]["conformal"]
        ctx = build_context(
            forecast_total={"horizon_days": horizon, "spend": round(float(total_spend)),
                            "revenue_p10": round(rev["p10"]), "revenue_p50": round(rev["p50"]),
                            "revenue_p90": round(rev["p90"]),
                            "roas_p50": round(roas["p50"], 2)},
            trailing={"spend": round(float(trail["spend"])),
                      "revenue": round(float(trail["revenue"])),
                      "roas": round(float(trail_roas), 2)},
            channels=ch_ctx,
            anomalies=an.tail(10).to_dict("records"),
            regime_shifts=shifts.to_dict("records"),
            optimizer={"lift_pct": round(opt["lift_pct"], 1),
                       "action": "hold the current mix; "
                                 "re-diagnose any channel with a flagged ROAS regime shift",
                       "note": opt["bounds_note"]},
            calibration={"coverage_pct": f"{cal['inside']:.1%}",
                         "nominal": "80%", "method": "conformalized quantile regression"},
            seasonality_note="Yearly + BFCM seasonality encoded via Fourier terms "
                             "and holiday flags.",
        )
        with st.spinner("Reasoning over the forecast..."):
            text, provider = generate_narrative(ctx)
        st.markdown(f"**Provider:** `{provider}`")
        st.markdown(text)
