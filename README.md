# AIgnition 3.0 — Probabilistic Revenue & ROAS Forecasting

**Team SyntaxError · LNMIIT Jaipur**

A probabilistic revenue & ROAS forecasting utility for e-commerce digital
marketing agencies. Ingests channel-level ad data (Google, Meta, Microsoft),
produces **P10/P50/P90 forecasts** (never point estimates) for revenue and
blended ROAS over 30/60/90-day horizons at three granularities (aggregate,
channel, campaign type), simulates **what-if budget scenarios** with
diminishing-returns response curves, recommends **optimal budget allocation**,
and generates an **AI causal narrative** explaining why the forecast moves and
what risks to watch.

---

> ## ⚠️ TODO BEFORE SUBMITTING — output format
> The `predictions.csv` column schema in [`src/schema.py`](src/schema.py)
> (`OUTPUT_COLUMNS`) is our proposed format. **Verify it against the official
> launch doc / organizer email.** Right answers in the wrong format score
> zero. The schema is a single-source-of-truth constant — a format change is
> a one-line edit.

---

## Quick start (scoring pipeline)

Python **3.12** (developed and tested on 3.12; all versions pinned in
`requirements.txt`).

```bash
git clone <this-repo>
cd aignition-forecasting
pip install -r requirements.txt
./run.sh ./data ./pickle/model.pkl ./output/predictions.csv
# or with defaults:
bash run.sh
```

`run.sh` accepts three positional args `(DATA_DIR, MODEL_PATH, OUTPUT_PATH)`
with the defaults above. It runs feature generation + prediction in one shot
using the **pre-trained, committed** model at `pickle/model.pkl` — no
retraining, no network calls, no prompts, no absolute paths. CSVs in `data/`
are discovered dynamically and identified by column fingerprint, never by
filename.

## Retraining (after replacing `data/`)

```bash
python -m src.train --data-dir ./data --model ./pickle/model.pkl
```

Prints the calibration report (before/after conformal correction) and rewrites
the pickle. The conformal correction and spend shares are recomputed from the
data — nothing is hardcoded.

## Demo dashboard (React + FastAPI)

```bash
pip install -r requirements.txt -r requirements-demo.txt
cd frontend && npm install && npm run build && cd ..
uvicorn backend.app.main:app --port 8000
# open http://localhost:8000
```

Frontend development (hot reload; proxies /api to :8000):

```bash
cd frontend && npm run dev
```

The legacy Streamlit prototype is still available: `streamlit run app.py`.

Optional (for LLM narratives — the app works with zero keys via a template
fallback). Put keys in a `.env` at the repo root (gitignored, see
`.env.example`) or export them:

```bash
export GEMINI_API_KEY="..."   # aistudio.google.com — primary
export HF_TOKEN="hf_..."      # huggingface.co/settings/tokens — secondary
```

## Tests

```bash
pip install pytest
python -m pytest tests/ -v
```

Covers: quantile monotonicity, non-negativity, uncertainty widening with
horizon, output schema + fresh-write, conformal calibration (≈10/80/10),
filename-agnostic ingestion, **no network access in the scoring path**, and
clean unpickling.

## What's inside

| Path | Role |
|---|---|
| `run.sh` | Scoring entry point (feature gen + predict, one shot) |
| `src/schema.py` | Single source of truth: I/O columns, constants, model config |
| `src/ingest.py` | Dynamic CSV discovery, column mapping, cleaning |
| `src/validate.py` | Hard-error vs warning validation report |
| `src/generate_features.py` | Weekly aggregation + 19-feature table |
| `src/train.py` | 3 quantile XGBoost models + conformal correction → pickle |
| `src/predict.py` | Horizon forecasts → `predictions.csv` |
| `src/budget_sim.py` | Response curves + SLSQP optimal allocation |
| `src/anomaly.py` | ROAS anomaly & regime-shift detection |
| `src/ai_narrative.py` | LLM causal summaries (demo path ONLY — never in scoring) |
| `backend/` | FastAPI app: routers → services → model store (demo path ONLY) |
| `frontend/` | React + TypeScript dashboard (Vite), served by the API |
| `app.py` | Legacy Streamlit dashboard (demo path ONLY) |
| `docs/` | [Methodology](docs/methodology.md) · [Architecture](docs/architecture.md) |

## Method in one paragraph

We predict **ROAS, not revenue** (revenue = spend × predicted ROAS), with three
XGBoost quantile models (α = 0.10/0.50/0.90) over weekly per-(channel,
campaign-type) features: planned spend, lags, rolling means, calendar/holiday
flags and Fourier seasonality. Raw quantile regression under-covers, so we apply
**conformalized quantile regression** for a finite-sample coverage guarantee —
empirical coverage lands within a few points of the nominal 80% band. Because
spend is an **input feature**, we can sweep it to produce budget-response
curves and run a bounded SLSQP allocator — something pure time-series models
structurally cannot do.

> **Note on `data/`:** the committed folder contains the real AIgnition
> campaign CSVs (Google, Meta, Bing) that the model is trained on. The grader
> overwrites this folder with held-out data and re-runs the pipeline via
> `run.sh`.

## Honest limitations

- Lag features are held constant across future weeks (no recursive updating);
  weekly P50 lines are therefore near-flat within a horizon. Rolling-origin
  recursive forecasting is the natural next step.
- Summed weekly quantiles approximate period quantiles (quantiles are not
  additive); conformal calibration is at the weekly grain.
- The optimizer is deliberately confined to ±40% of the current plan — outside
  historically observed spend, the model extrapolates and its claims are not
  trustworthy.
