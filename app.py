"""AIgnition 3.0 — Streamlit dashboard (DEMO PATH ONLY).

Run:  streamlit run app.py
Needs: pip install -r requirements.txt -r requirements-demo.txt

This app (and only this app) imports src/ai_narrative.py. The scoring path
(run.sh) never touches this file.
"""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import theme
from src import anomaly, schema, budget_sim
from src.ai_narrative import build_context, generate_narrative
from src.generate_features import generate
from src.predict import derive_budget_plan, forecast_groups, load_bundle

st.set_page_config(page_title="AIgnition 3.0 — Revenue & ROAS Forecasts",
                   layout="wide")
theme.inject_css()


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

st.markdown("<h1>AIgnition 3.0</h1>", unsafe_allow_html=True)
st.markdown(
    "<p class='lede'>Forecasts of revenue and return on ad spend for each "
    "channel, with an honest range around every number. Change a budget and the "
    "forecast updates. Built by team SyntaxError, LNMIIT Jaipur.</p>",
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------- sidebar ----
st.sidebar.header("Scenario")
horizon = st.sidebar.radio("Forecast horizon (days)", schema.HORIZONS_DAYS, index=0)

base_plan = derive_budget_plan(feats, horizon)
st.sidebar.subheader("Channel budgets for the period")
plan = {}
for ch in sorted(base_plan):
    plan[ch] = st.sidebar.slider(
        ch.title(), min_value=float(round(base_plan[ch] * 0.5)),
        max_value=float(round(base_plan[ch] * 2.0)),
        value=float(round(base_plan[ch])), step=float(max(round(base_plan[ch] * 0.05), 1)),
    )
st.sidebar.caption("The starting numbers match your average spend over the last "
                   "four weeks, split across campaign types the way you've split "
                   "them before. Drag a slider to try a different budget.")

groups = forecast_groups(bundle, feats, horizon, plan)
total_spend = groups["spend"].sum()
rev = {q: groups[f"revenue_{q}"].sum() for q in ("p10", "p50", "p90")}
roas = {q: rev[q] / total_spend for q in rev}

# trailing 4 weeks of actuals — the reality anchor
wk = feats.groupby("week_start")[["spend", "revenue"]].sum().sort_index()
trail = wk.tail(4).sum()
trail_roas = trail["revenue"] / trail["spend"] if trail["spend"] else 0

tabs = st.tabs(["Forecast", "Budget simulator", "Suggested allocation",
                "Anomalies & risk", "Written summary"])

# ---------------------------------------------------------------- forecast ---
with tabs[0]:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric(f"Projected revenue ({horizon}d)", money(rev["p50"]))
    c2.metric("Likely range (P10–P90)", f"{money(rev['p10'])} – {money(rev['p90'])}")
    c3.metric("Blended ROAS", f"{roas['p50']:.2f}x")
    c4.metric("Actual ROAS, last 4 weeks", f"{trail_roas:.2f}x")

    st.write("")
    ch_tbl = groups.groupby("channel", as_index=False)[
        ["spend", "revenue_p10", "revenue_p50", "revenue_p90"]].sum()
    ch_tbl["roas_p50"] = ch_tbl["revenue_p50"] / ch_tbl["spend"]

    theme.section("Revenue forecast by channel",
                  "Bars are the middle estimate. Whiskers show the P10–P90 range.")
    fig = go.Figure()
    fig.add_bar(
        x=ch_tbl["channel"], y=ch_tbl["revenue_p50"],
        marker_color=theme.channel_colors(ch_tbl["channel"]),
        marker_cornerradius=4,
        error_y=dict(type="data", symmetric=False,
                     array=ch_tbl["revenue_p90"] - ch_tbl["revenue_p50"],
                     arrayminus=ch_tbl["revenue_p50"] - ch_tbl["revenue_p10"],
                     color=theme.INK["band"], thickness=1.5, width=6),
        text=[money(v) for v in ch_tbl["revenue_p50"]],
        textposition="outside", textfont=dict(size=12, color=theme.INK["ink2"]),
        hovertemplate="%{x}<br>P50 revenue %{y:$,.0f}<extra></extra>",
    )
    theme.style_fig(fig, y_title="Revenue ($)", height=380)
    fig.update_yaxes(tickformat="$.2s")
    st.plotly_chart(fig, use_container_width=True)

    left, right = st.columns(2, gap="large")
    with left:
        theme.section("Revenue by campaign type")
        show = groups.copy()
        for c in ("spend", "revenue_p10", "revenue_p50", "revenue_p90"):
            show[c] = show[c].round(0)
        st.dataframe(
            show[["channel", "campaign_type", "spend",
                  "revenue_p10", "revenue_p50", "revenue_p90"]],
            use_container_width=True, hide_index=True,
            column_config={
                "spend": st.column_config.NumberColumn("Spend", format="$%d"),
                "revenue_p10": st.column_config.NumberColumn("Revenue P10", format="$%d"),
                "revenue_p50": st.column_config.NumberColumn("Revenue P50", format="$%d"),
                "revenue_p90": st.column_config.NumberColumn("Revenue P90", format="$%d"),
            },
        )
    with right:
        theme.section("The range gets wider further out",
                      "Expected: 90 days ahead is harder to call than 30, so the "
                      "P10–P90 band grows.")
        widths = []
        for h in schema.HORIZONS_DAYS:
            gh = forecast_groups(bundle, feats, h)
            widths.append({"horizon": f"{h}d",
                           "band": gh["revenue_p90"].sum() - gh["revenue_p10"].sum()})
        wdf = pd.DataFrame(widths)
        figw = go.Figure(go.Bar(
            x=wdf["horizon"], y=wdf["band"], marker_color=theme.ACCENT,
            marker_cornerradius=4,
            hovertemplate="%{x}<br>Band width %{y:$,.0f}<extra></extra>"))
        theme.style_fig(figw, y_title="P90 − P10 revenue ($)", height=300)
        figw.update_yaxes(tickformat="$.2s")
        st.plotly_chart(figw, use_container_width=True)

    cal = bundle["calibration"]["conformal"]
    st.caption(f"In back-testing, {cal['inside']:.0%} of actual results landed "
               f"inside the P10–P90 range. We aim for 80%, so the range is doing "
               f"its job — treat it as a real spread, not decoration.")

# ---------------------------------------------------------------- simulator --
with tabs[1]:
    theme.section(
        "How revenue responds to budget",
        "Each line moves one channel's budget from half your plan to double it, "
        "holding the others fixed. Because spend feeds the model directly, we can "
        "answer “what if I put more here?”")
    curves = _response_curves(horizon)
    fig2 = go.Figure()
    for ch, g in curves.groupby("channel"):
        fig2.add_scatter(x=g["spend"], y=g["revenue_p50"], mode="lines+markers",
                         name=ch, line=dict(width=2.5, color=theme.CHANNEL_COLORS.get(ch, theme.ACCENT)),
                         marker=dict(size=7),
                         hovertemplate=f"{ch}<br>spend %{{x:$,.0f}}<br>revenue %{{y:$,.0f}}<extra></extra>")
    theme.style_fig(fig2, x_title="Channel spend ($)", y_title="Revenue P50 ($)",
                    height=400, legend=True, hover="closest")
    fig2.update_xaxes(tickformat="$.2s")
    fig2.update_yaxes(tickformat="$.2s")
    st.plotly_chart(fig2, use_container_width=True)

    theme.section("ROAS falls as you spend more",
                  "Return on each extra dollar drops as a channel scales — that's "
                  "diminishing returns, and it's why a single budget isn't optimal "
                  "forever.")
    fig3 = go.Figure()
    for ch, g in curves.groupby("channel"):
        fig3.add_scatter(x=g["budget_multiplier"], y=g["roas_p50"], mode="lines+markers",
                         name=ch, line=dict(width=2.5, color=theme.CHANNEL_COLORS.get(ch, theme.ACCENT)),
                         marker=dict(size=7),
                         hovertemplate=f"{ch}<br>%{{x:.1f}}x plan<br>ROAS %{{y:.2f}}<extra></extra>")
    theme.style_fig(fig3, x_title="Budget vs. current plan (1.0 = today)",
                    y_title="ROAS", height=380, legend=True)
    st.plotly_chart(fig3, use_container_width=True)

# ---------------------------------------------------------------- optimizer --
with tabs[2]:
    theme.section(
        "Suggested budget split",
        "The mix that gives the most projected revenue — but only within ±40% "
        "of your current spend per channel, so the suggestion stays in a range the "
        "data actually supports.")
    opt = _optimizer(horizon)
    rows = []
    for ch in opt["channels"]:
        cur, new = opt["current_plan"][ch], opt["optimal_plan"][ch]
        rows.append({"Channel": ch.title(), "Current": money(cur),
                     "Suggested": money(new), "Change": f"{(new / cur - 1) * 100:+.1f}%"})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    c1, c2, c3 = st.columns(3)
    c1.metric("Revenue at current split", money(opt["current_revenue_p50"]))
    c2.metric("Revenue at suggested split", money(opt["optimal_revenue_p50"]))
    c3.metric("Difference", f"{opt['lift_pct']:+.1f}%")

    st.caption(f"{opt['bounds_note']}. We could show a bigger number by letting the "
               f"optimizer push spend far past anything you've actually run, but "
               f"that would be guessing rather than forecasting.")
    st.caption("A small difference is good news: your current split is already "
               "close to the best the model can find. The ongoing value is catching "
               "when a channel's performance shifts — see the next tab.")

# ---------------------------------------------------------------- anomalies --
with tabs[3]:
    theme.section("Channels whose ROAS has shifted",
                  "A sustained change in a channel's return, not a one-week blip.")
    shifts = anomaly.detect_regime_shifts(feats)
    if len(shifts):
        st.dataframe(shifts, use_container_width=True, hide_index=True)
        worst = shifts.iloc[shifts["change_pct"].abs().idxmax()]
        st.error(f"{worst['channel'].title()}: ROAS dropped from "
                 f"{worst['historical_roas']}x to {worst['recent_roas']}x "
                 f"({worst['change_pct']:+.0f}%). Worth diagnosing before more "
                 f"budget goes in.")
    else:
        st.success("No channel-level shifts detected.")

    theme.section("Unusual weeks",
                  "Weeks where ROAS was more than 1.5 standard deviations from its "
                  "recent average.")
    an = anomaly.detect_anomalies(feats)
    st.dataframe(an.tail(25), use_container_width=True, hide_index=True)

    theme.section("Weekly ROAS by channel")
    wk_ch = (feats.groupby(["channel", "week_start"], as_index=False)
                  [["spend", "revenue"]].sum())
    wk_ch["roas"] = wk_ch["revenue"] / wk_ch["spend"]
    fig4 = go.Figure()
    for ch, g in wk_ch.groupby("channel"):
        fig4.add_scatter(x=g["week_start"], y=g["roas"], mode="lines", name=ch,
                         line=dict(width=2, color=theme.CHANNEL_COLORS.get(ch, theme.ACCENT)),
                         hovertemplate=f"{ch}<br>%{{x|%b %d, %Y}}<br>ROAS %{{y:.2f}}<extra></extra>")
    theme.style_fig(fig4, y_title="ROAS", height=400, legend=True, hover="x unified")
    st.plotly_chart(fig4, use_container_width=True)

# ---------------------------------------------------------------- narrative --
with tabs[4]:
    theme.section(
        "Written summary",
        "A short read-out of the numbers above, in plain language. Uses Gemini if "
        "an API key is set, and falls back to a local template otherwise.")
    if st.button("Write the summary", type="primary"):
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
            seasonality_note="Yearly and Black-Friday/Cyber-Monday seasonality "
                             "encoded via Fourier terms and holiday flags.",
        )
        with st.spinner("Writing…"):
            text, provider = generate_narrative(ctx)
        st.caption(f"Written by: {provider}")
        with st.container(border=True):
            st.markdown(text)
