# German Airport Express-Bus Feasibility Analysis

A data-driven feasibility analysis for a Dublin-Express-style airport-to-city-center express bus service in Germany, covering all 28 German commercial airports.

## Project structure

```
german-airport-express-feasibility/
├── data/raw/
│   ├── airports.csv                  # All 28 German airports: passengers (2023-2025), transit status, existing bus service
│   └── business_case_inputs.csv      # Sourced fares, distances, travel times, cost benchmarks (every figure traceable to a source)
├── notebooks/
│   ├── 00_data_understanding.ipynb       # Data load, validation, TEN-T Regulation context (Munich/Hamburg rail mandate)
│   ├── 01_transit_gap_scoring.ipynb      # Opportunity-ranks all 28 airports on transit gap × bus status
│   ├── 02_business_case.ipynb            # Full business case: Dortmund (primary) & Bremen (secondary)
│   ├── 03_growth_projection.ipynb        # 5-year CAGR-based growth projection + NPV (3% EC discount rate)
│   ├── 04_portfolio_rollout.ipynb        # Extends the model to Munster/Osnabrueck & Paderborn; national portfolio total
│   └── 05_affordability.ipynb            # Price-gap vs. taxi + minimum-wage affordability benchmark; breakeven fares
├── streamlit_app.py                  # Interactive dashboard (all 6 analyses, live fare/scenario sliders)
└── requirements.txt
```

## Key findings

- **Dortmund and Bremen are the strongest express-bus opportunities in Germany** — both profitable even under conservative ridership assumptions, with 5-year NPVs of ~EUR 13.1M and ~EUR 5.9M respectively.
- **Münster/Osnabrück is a real, moderate-confidence opportunity**; **Paderborn is marginal as currently priced**, but a modest fare increase (~EUR 7.80 to ~EUR 8.90) would make it break even — a pricing fix, not a dead end.
- **All four routes would be 60-87% cheaper than taxi** and cost a consistent ~30-43 minutes of minimum-wage work, regardless of airport — genuinely affordable, not just profitable.
- **The EU TEN-T Regulation rail mandate (Munich, Hamburg, >12M passengers, 2040 deadline) is a separate, rail-only legal requirement** that a bus cannot satisfy — kept structurally apart from the bus opportunity analysis throughout.

## Running this project

```bash
python -m venv venv
venv\Scripts\Activate.ps1          # Windows PowerShell
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Notebooks can be run in order (00 through 05) from the `notebooks/` folder; each is self-contained and reloads the data it needs.

## Data integrity notes

- Every figure in `business_case_inputs.csv` carries a `confidence` flag (`verified`, `unverified`, `unverified_conflicting`, or `assumed`) and a `source` column — nothing is presented as fact without a traceable origin.
- Ridership capture rates and operating cost-per-km are explicitly modeled as scenario ranges (conservative/base/optimistic), not single invented numbers, since no public modal-split data exists for German airport ground access.
- The smallest 9 airports (by passenger volume) are deliberately **not** force-fit into fixed-route financials — their data remains unverified placeholder data, and their volumes are too low for a scheduled service regardless. They're addressed qualitatively against a real existing precedent (Paderborn's own on-demand ioki/DB Regio Bus shuttle).