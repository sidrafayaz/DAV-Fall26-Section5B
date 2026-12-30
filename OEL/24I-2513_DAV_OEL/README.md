# CityLight Recovery Observatory

**24I-2513 · Data Analysis and Visualization · Open Ended Lab**

An auditable analysis, investment decision system and public feeder atlas built from the supplied **synthetic calendar-year 2025** CityLight data. Every reported result is computed from the source files, with uncertainties and exclusions preserved.

## Open the experience

Open `web/index.html` directly in a browser. It works offline, including its fonts and bundled data. For a local server, run:

```bash
./start.sh
```

Then visit **http://127.0.0.1:8766/web/**. Set `CITYLIGHT_PORT` to change the port. No account, API key or cloud service is required.

Use **Boardroom** to compare the recommended plan with cash-first and reliability-first allocations. Use **Public atlas** to explore every feeder, select a feeder and follow its monthly record. The effectiveness slider and Current/Expected switch show modeled outcomes; they do not claim observed improvements. The Evidence view explains the audit, statistical limitations and measures.

## Reproduce the analysis

Python 3.11 or later is recommended. From this folder:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python pipeline.py
.venv/bin/python -m unittest discover -s tests -v
```

Alternatively use the supplied notebook in Jupyter or VS Code. Outputs are already saved for review. The raw files are retained unchanged under `data/raw/`; the pipeline writes its cleaned tables and audit evidence separately.

## What to inspect

- **Notebook:** the complete analytical walkthrough, with saved execution outputs.
- **Report and board recommendation:** `docs/`; the board recommendation is one page.
- **Workflow:** `docs/workflow.svg` and `docs/workflow.pdf`.
- **Interactive web files:** `web/`; all assets are local.
- **Trusted exports and audit:** `output/` and `data/processed/`.
- **Semantic model:** `model/`, explaining relationships, filter context and calculated measures.
- **Decision log:** the rationale, rejected alternatives and unresolved questions accompany the computed outputs and report.

## Important interpretation

Unbilled energy is not a measurement of theft. Missing readings are not zero. High loss or a long outage can be a real warning rather than a data-entry error. Field notes support specific decisions; they do not license speculative repairs.

The investment effects are supplied ranges, not causal estimates learned from this dataset. Cash recovery is gross, not profit. Simple payback is conditional on repeatable annual operating profiles; it does not mean the same outstanding bill can be collected repeatedly. The dataset lacks procurement costs, operating costs and discount rates, so NPV and profit claims would be unsupported.

Outage duration is feeder-level service unavailability. Consumer-exposure calculations assume the recorded feeder interruption affects its registered consumers; this is not measured customer-level SAIDI. Statistical relationships are observational, and feeder comparisons have different sizes, loads and consumer mixes.

## Submission

The adjacent ZIP contains the source data, reproducible code, executed notebook, trusted exports, reports, web experience, workflow and verification evidence. No credentials or local Python environments are included.

## Reference-led interface

The interface adapts the user's local Aurelane and BidPilot references: a persistent navy workspace rail, compact breadcrumbs, white bordered work surfaces, self-hosted Manrope, contextual details, moving active navigation and short interruption-safe transitions. CityLight keeps its own identity and uses no copied company logos or commercial claims. All motion respects reduced-motion settings.

## Rebuild the optional BI model and documents

```bash
.venv/bin/python model/build_model.py
.venv/bin/python verify_submission.py
.venv/bin/python -m pip install -r docs/requirements.txt
.venv/bin/python docs/build_report.py
```

The SQLite model and PDF authoring step are optional for exploring the already-generated web app. Rebuild the documents after changing analysis inputs so the recommendation and report stay synchronized.

## Emergency board memo

The active submission applies `reference/Open_Ended_Lab_Memo.docx`: the investment cap is **Rs 70 million**, every region receives at least one improvement, and Rural supplied-energy readings for September–December 2025 are divided by **1.14**. Billing, payments, peak loads and outages are unchanged by this correction. The audit records every affected source row.

`output/revision.json` and the notebook show the before/after figures, entries and departures, changed options and disadvantaged regions. `history/original_dashboard.json` preserves the original Rs 100 million analysis for comparison; it is not the active recommendation. The original dashboard is included in this submission for the required comparison.

Short plain-English explanations sit directly beneath the notebook and report results. There is no separate demo guide.
