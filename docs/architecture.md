# Architecture

## Two strictly separated paths

```
SCORING PATH (run.sh — no network, no prompts, deterministic)
┌──────────┐   ┌──────────┐   ┌───────────┐   ┌────────────────────┐   ┌──────────────────┐
│  data/*  │──▶│ ingest.py│──▶│validate.py│──▶│generate_features.py│──▶│    predict.py    │
│ (glob'd) │   │ map+clean│   │ hard/warn │   │ weekly + 19 feats  │   │ + pickle/model.pkl│
└──────────┘   └──────────┘   └───────────┘   └────────────────────┘   └────────┬─────────┘
                                                                                ▼
                                                                    output/predictions.csv

DEMO PATH (app.py — Streamlit; the ONLY place LLMs live)
┌────────┐   ┌──────────────┐  ┌────────────┐  ┌─────────────────────────────┐
│ app.py │──▶│ budget_sim.py│  │ anomaly.py │  │ ai_narrative.py             │
└────────┘   │ curves+SLSQP │  │ regime     │  │ Gemini → HF → template      │
             └──────────────┘  │ shifts     │  │ (never raises, keys via env)│
                               └────────────┘  └─────────────────────────────┘
```

Both demo modules `budget_sim.py`/`anomaly.py` are network-free and reuse the
scoring path's forecasting core (`predict.forecast_groups`). `ai_narrative.py`
is the only module that touches the network and is imported **only** by
`app.py` — never by anything `run.sh` reaches. The test suite enforces this
(socket access is denied during a full scoring run, and scoring sources are
scanned for the forbidden import).

## The scoring contract, and how each requirement is met

| Grader requirement | Where it's satisfied |
|---|---|
| `./run.sh DATA_DIR MODEL_PATH OUTPUT_PATH` | `run.sh`, 3 positional args + defaults, `set -euo pipefail` |
| Fresh env, `pip install -r requirements.txt` | every version pinned; scoring deps only |
| Held-out data dropped into `data/` | glob + column-fingerprint file identification; no filenames hardcoded |
| No retraining | pre-trained `pickle/model.pkl` committed; self-contained bundle |
| Deterministic | seeds fixed; no randomness at predict time |
| No network / prompts / absolute paths | scoring modules import nothing network-capable; test-enforced |
| Fresh output every run | `to_csv(..., index=False)` overwrite, never append |

## The model bundle (self-contained pickle)

```python
{
  "p10" / "p50" / "p90":  XGBRegressor (quantile objective),
  "feature_cols":          ordered feature list,
  "channel_enc" / "camptype_enc":  plain-dict label encoders,
  "conformal_correction":  float (recomputed at train time),
  "spend_share":           DataFrame — historical campaign-type spend share
                           per channel (REQUIRED at predict time; held-out
                           data can't reproduce it),
  "calibration":           before/after coverage stats (surfaced in the demo),
  "trained_on":            UTC timestamp,
}
```

Plain-dict encoders (instead of sklearn objects) shrink the unpickling
surface: only pandas/numpy/xgboost need to match, and all are pinned.

Unseen categories at predict time encode to −1 — XGBoost treats it as just
another numeric value, so new campaign types in held-out data degrade
gracefully instead of crashing.

## Robustness decisions worth noticing

- **Column-fingerprint file detection.** The grader's files could be renamed;
  we identify Google/Meta/Bing exports by their characteristic columns.
- **Validation with severity levels.** Hard errors abort (`set -euo pipefail`
  surfaces them); data-quality warnings are logged and the run continues.
  The pipeline never silently emits a bad predictions file.
- **Horizons anchored to the data.** Forecast windows start at the last date
  present in the (held-out) data, not a calendar constant.
- **Spend shares renormalized over present groups.** If held-out data lacks
  some campaign types, bundle shares are renormalized over what exists; fully
  unknown groups fall back to their observed share in the new data.
- **Optimizer guardrails.** ±40% symmetric bounds keep the allocator inside
  the spend range the model has actually observed (see methodology §7).

## AI narrative layer — provider strategy

```
GEMINI_API_KEY set? → Gemini (gemini-2.0-flash)     — primary, free tier
  ↓ absent/failed
HF_TOKEN set?       → HF Inference API (Mistral-7B-Instruct, ungated)
  ↓ absent/failed
                    → rule-based template            — zero network, never fails
```

`generate_narrative()` never raises; every backend failure logs one line and
falls through. Dead wifi or an expired key mid-demo produces a coherent
template narrative, not a stack trace — graceful degradation by design.

**Privacy angle:** supporting an open-model backend (HF Inference API today,
fully local `transformers` as a documented option) means an agency that won't
send client revenue data to a third-party API can still use the narrative
layer on its own infrastructure. Frontier-API-only stacks cannot make that
claim.

The quality lever is the **structured context object**, not the model choice:
the LLM receives forecast quantiles, the trailing-30d reality anchor,
per-channel economics, detected anomalies/regime shifts, the optimizer verdict
(including why unconstrained results are rejected) and the calibration
statement — and is prompted, in a senior-analyst persona, to reason causally,
name the risk mechanism, and give one actionable recommendation. Feeding it a
bare table and asking to "summarize" produces paraphrase; feeding it evidence
produces analysis.
