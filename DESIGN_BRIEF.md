# Frontend brief — AIgnition 3.0 dashboard

Design the frontend for this app. The UI lives in `app.py` (Streamlit) with
styling helpers in `theme.py`. All data/model logic is in `src/` — do not
modify anything in `src/`, `run.sh`, `pickle/`, or `data/` (that is the graded
pipeline).

## What the product is

A revenue and ROAS forecasting tool for three ad channels (Google, Meta,
Microsoft). Every forecast comes with a P10–P90 uncertainty range. Users can
change channel budgets and see the forecast update.

## Layout

**Sidebar — Scenario controls**
- Forecast horizon selector: 30 / 60 / 90 days
- One budget slider per channel (defaults come from recent spend pacing)

**Main area — header + 5 tabs**

1. **Forecast**
   - 4 headline metrics: projected revenue, P10–P90 range, blended ROAS,
     actual ROAS of the last 4 weeks
   - Bar chart: revenue forecast per channel with uncertainty whiskers
   - Table: forecast broken down by campaign type
   - Small chart: how the uncertainty band widens at 60/90 days
   - One line noting the range is back-tested (80% of outcomes land inside it)

2. **Budget simulator**
   - Line chart: revenue vs. spend per channel (response curves)
   - Line chart: ROAS vs. budget multiplier (shows diminishing returns)

3. **Suggested allocation**
   - Table: current vs. suggested budget per channel with % change
   - 3 metrics: revenue at current split, at suggested split, difference
   - Note explaining the ±40% guardrails and why a small lift is good news

4. **Anomalies & risk**
   - Table + alert: channels whose ROAS has shifted (Microsoft is the big one
     in this data — make it prominent, it's the product's selling point)
   - Table: unusual weeks (ROAS far from its recent average)
   - Line chart: weekly ROAS history per channel

5. **Written summary**
   - One button that generates a plain-language summary of the numbers
     (takes ~10s — needs a loading state)
   - Result shown with a small caption naming the provider (gemini/template)

## Quality bar

- Should look like a real production analytics product, not a demo
- All copy in plain human English — no emojis, no hype words
- Charts readable at a glance: labeled values, formatted money, tooltips
- Consistent spacing between sections
- Design choices (colors, font, etc.) are yours — keep it professional
