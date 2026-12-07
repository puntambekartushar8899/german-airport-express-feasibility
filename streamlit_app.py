import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title="German Airport Express Feasibility", layout="wide")

DATA_DIR = Path(__file__).parent / "data" / "raw"

BLUE, ORANGE, AQUA, YELLOW, RED = "#257de0", "#f47230", "#00b894", "#f2a600", "#ec4647"

@st.cache_data
def load_data():
    airports = pd.read_csv(DATA_DIR / "airports.csv")
    inputs = pd.read_csv(DATA_DIR / "business_case_inputs.csv")
    return airports, inputs

airports, inputs = load_data()

TRANSIT_GAP_MAP = {"direct_fast": 0.0, "direct_metro": 0.2, "tram_only": 0.6, "none": 1.0, "unclear": 0.5}
BUS_MULTIPLIER_MAP = {"yes": 0.1, "yes_limited": 0.5, "no": 1.0, "unknown": 0.7}

@st.cache_data
def score_airports(df):
    df = df.copy()
    df["passengers_millions"] = df["passengers_2025"] / 1_000_000
    df["transit_gap_score"] = df["local_transit_status"].map(TRANSIT_GAP_MAP)
    df["bus_status_multiplier"] = df["existing_dedicated_bus"].map(BUS_MULTIPLIER_MAP)
    df["opportunity_score"] = df["passengers_millions"] * df["transit_gap_score"] * df["bus_status_multiplier"]
    return df.sort_values("opportunity_score", ascending=False)

ranked = score_airports(airports)

# Portfolio: Dortmund/Bremen at their upgraded 30-min frequency (justified - short routes),
# FMO/Paderborn at their REALISTIC existing 60-min frequency (a blind 30-min upgrade broke
# their economics on longer routes - see Notebook 04).
PORTFOLIO = {
    "DTM": {"airport_name": "Dortmund", "fare_eur": 10.00, "frequency_min": 30, "travel_time_min": 22, "distance_km": 13},
    "BRE": {"airport_name": "Bremen", "fare_eur": 7.00, "frequency_min": 30, "travel_time_min": 11, "distance_km": 4.6},
    "FMO": {"airport_name": "Munster/Osnabrueck", "fare_eur": 8.00, "frequency_min": 60, "travel_time_min": 35, "distance_km": 25},
    "PAD": {"airport_name": "Paderborn", "fare_eur": 7.80, "frequency_min": 60, "travel_time_min": 22, "distance_km": 18},
}
for code, s in PORTFOLIO.items():
    s["passengers_2025"] = int(airports.loc[airports["iata"] == code, "passengers_2025"].iloc[0])
    s["passengers_2023"] = int(airports.loc[airports["iata"] == code, "passengers_2023"].iloc[0])

TAXI_FARE_EUR = {"DTM": 35.00, "BRE": 17.50, "FMO": 35.00, "PAD": 60.00}
MIN_WAGE_EUR_PER_HOUR = 13.90
OPERATING_HOURS_PER_DAY = 16
OPERATING_DAYS_PER_YEAR = 365
LAYOVER_MIN_EACH_END = 10
DISCOUNT_RATE = 0.03  # EC reference social discount rate, Economic Appraisal Vademecum 2021-2027
COLOR_MAP = {"Dortmund": BLUE, "Bremen": ORANGE, "Munster/Osnabrueck": AQUA, "Paderborn": YELLOW}

def compute_economics(code, s, capture_rate, cost_per_km, fare_eur):
    trips_per_direction_per_day = (OPERATING_HOURS_PER_DAY * 60) / s["frequency_min"]
    annual_km = trips_per_direction_per_day * 2 * s["distance_km"] * OPERATING_DAYS_PER_YEAR
    cycle_time_min = (s["travel_time_min"] * 2) + (LAYOVER_MIN_EACH_END * 2)
    vehicles_needed = int(np.ceil(cycle_time_min / s["frequency_min"]))
    annual_riders = s["passengers_2025"] * capture_rate
    annual_revenue = annual_riders * fare_eur
    annual_cost = annual_km * cost_per_km
    breakeven_fare = annual_cost / annual_riders if annual_riders > 0 else np.nan
    return {
        "annual_riders": annual_riders, "annual_revenue_eur": annual_revenue,
        "annual_cost_eur": annual_cost, "annual_profit_eur": annual_revenue - annual_cost,
        "vehicles_needed": vehicles_needed, "breakeven_fare_eur": breakeven_fare,
    }

st.title("German Airport Express-Bus Feasibility Analysis")
st.caption("Modeled on Dublin Express. Data-driven, not a prototype — every figure is sourced or explicitly flagged as an assumption.")

tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "Overview & TEN-T Context", "28-Airport Ranking", "Business Case & Fare Explorer",
    "5-Year Growth Projection", "Affordability", "Methodology & Sources",
])

# --- Tab 1 ---
with tab1:
    st.header("Two separate issues, deliberately kept apart")
    col1, col2 = st.columns(2)
    with col1:
        st.subheader("EU TEN-T Regulation (legal, rail-only)")
        st.markdown(
            "Regulation (EU) 2024/1679 requires airports above **12 million annual passengers** "
            "to have a long-distance rail connection by **2040**. This cannot be satisfied by a bus.\n\n"
            "- **Munich** (43.4M passengers): S-Bahn only, no long-distance rail yet (Erdinger Ringschluss pending).\n"
            "- **Hamburg** (14.8M passengers): S-Bahn only; plans less concrete.\n\n"
            "Neither airport appears in the bus opportunity ranking — a bus cannot substitute for "
            "required rail infrastructure."
        )
    with col2:
        st.subheader("The express-bus opportunity (this project's focus)")
        st.markdown(
            "Mid-tier airports with **no rail/metro link at all** are where an express bus is the "
            "actual answer — proven to work today in Germany (Memmingen, Hahn, Weeze, Karlsruhe/Baden-Baden).\n\n"
            "This project ranks all 28 German airports on exactly this gap, builds a full business case "
            "for the top 4, projects growth, and checks real affordability."
        )

# --- Tab 2 ---
with tab2:
    st.header("Opportunity score across all 28 airports")
    st.latex(r"\text{opportunity\_score} = \text{passengers}_{2025,\,M} \times \text{transit\_gap\_score} \times \text{bus\_status\_multiplier}")
    chart_df = ranked[ranked["opportunity_score"] > 0].sort_values("opportunity_score", ascending=True)
    fig = px.bar(chart_df, x="opportunity_score", y="airport_name", orientation="h", text="opportunity_score",
                 color_discrete_sequence=[BLUE], labels={"opportunity_score": "Opportunity Score", "airport_name": "Airport"})
    fig.update_traces(texttemplate="%{text:.2f}", textposition="outside")
    fig.update_layout(height=600, showlegend=False, margin=dict(l=180, r=40, t=20, b=40))
    st.plotly_chart(fig, use_container_width=True)
    with st.expander("See full data table (all 28 airports)"):
        st.dataframe(ranked[["iata", "airport_name", "passengers_2025", "local_transit_status",
                              "existing_dedicated_bus", "opportunity_score"]].reset_index(drop=True))

# --- Tab 3 ---
with tab3:
    st.header("Business case & live fare explorer")
    st.markdown("Global sliders affect all 4 routes. Each airport also has its own fare slider — "
                "try raising Paderborn's fare to see what it takes to break even.")

    gcol1, gcol2 = st.columns(2)
    capture_rate = gcol1.slider("Ridership capture rate", 0.01, 0.25, 0.10, 0.01, format="%.0f%%")
    cost_per_km = gcol2.slider("Operating cost per vehicle-km (EUR)", 1.50, 6.00, 3.00, 0.10)

    cols = st.columns(4)
    results = []
    for col, (code, s) in zip(cols, PORTFOLIO.items()):
        with col:
            st.subheader(s["airport_name"])
            fare = st.slider(f"Fare (EUR)", 1.00, 20.00, float(s["fare_eur"]), 0.10, key=f"fare_{code}")
            r = compute_economics(code, s, capture_rate, cost_per_km, fare)
            results.append({"airport": s["airport_name"], **r})
            st.metric("Annual profit", f"€{r['annual_profit_eur']:,.0f}")
            st.caption(f"Breakeven fare: €{r['breakeven_fare_eur']:.2f} | {r['vehicles_needed']} vehicles | "
                       f"{r['annual_riders']:,.0f} riders/yr")

    results_df = pd.DataFrame(results)
    fig2 = px.bar(results_df, x="airport", y="annual_profit_eur", color="airport", color_discrete_map=COLOR_MAP,
                  text="annual_profit_eur", labels={"annual_profit_eur": "Annual Profit (EUR)", "airport": ""})
    fig2.update_traces(texttemplate="€%{text:,.0f}", textposition="outside")
    fig2.update_layout(height=400, showlegend=False, margin=dict(t=20, b=40))
    st.plotly_chart(fig2, use_container_width=True)

# --- Tab 4 ---
with tab4:
    st.header("5-year growth-projected outlook (base scenario)")
    st.warning(
        "Münster/Osnabrück's 2023-2025 CAGR (+12.5%/yr) is inflated by a one-off +29.5% jump in 2024 "
        "followed by a -2.3% pullback in 2025 — not steady organic growth like Dortmund/Bremen. "
        "Paderborn's CAGR is essentially flat (-0.8%/yr), independently reinforcing it as the weakest "
        "candidate. Shown as-is rather than smoothed, so the volatility is visible."
    )
    rows = []
    for code, s in PORTFOLIO.items():
        cagr = (s["passengers_2025"] / s["passengers_2023"]) ** (1/2) - 1
        for i, year in enumerate(range(2026, 2031), start=1):
            projected_passengers = s["passengers_2025"] * (1 + cagr) ** i
            r = compute_economics(code, {**s, "passengers_2025": projected_passengers}, 0.10, 3.00, s["fare_eur"])
            discounted_profit = r["annual_profit_eur"] / ((1 + DISCOUNT_RATE) ** i)
            rows.append({"airport": s["airport_name"], "year": year, "cagr_pct": round(cagr * 100, 2),
                         "annual_profit_eur": r["annual_profit_eur"], "discounted_profit_eur": discounted_profit})
    growth_df = pd.DataFrame(rows)

    fig3 = px.line(growth_df, x="year", y="annual_profit_eur", color="airport", color_discrete_map=COLOR_MAP,
                   markers=True, labels={"annual_profit_eur": "Projected Annual Profit (EUR)", "year": ""})
    fig3.update_layout(height=450, legend_title_text="", margin=dict(t=20, b=40))
    st.plotly_chart(fig3, use_container_width=True)

    st.subheader("5-year NPV summary (3% EC reference discount rate)")
    summary = growth_df.groupby("airport").agg(cagr_pct=("cagr_pct", "first"),
                                                 nominal_total=("annual_profit_eur", "sum"),
                                                 npv_total=("discounted_profit_eur", "sum")).reset_index()
    st.dataframe(summary.style.format({"cagr_pct": "{:.2f}%", "nominal_total": "€{:,.0f}", "npv_total": "€{:,.0f}"}))

# --- Tab 5 ---
with tab5:
    st.header("Affordability / price-gap analysis")
    rows = []
    for code, s in PORTFOLIO.items():
        r = compute_economics(code, s, 0.10, 3.00, s["fare_eur"])
        taxi = TAXI_FARE_EUR[code]
        rows.append({
            "airport": s["airport_name"], "proposed_fare_eur": s["fare_eur"],
            "breakeven_fare_eur": round(r["breakeven_fare_eur"], 2), "taxi_fare_eur": taxi,
            "pct_savings_vs_taxi": round((taxi - s["fare_eur"]) / taxi * 100, 1),
            "min_wage_minutes_for_bus": round(s["fare_eur"] / (MIN_WAGE_EUR_PER_HOUR / 60), 1),
        })
    afford_df = pd.DataFrame(rows)
    st.dataframe(afford_df)

    chart_data = []
    for _, row in afford_df.iterrows():
        chart_data.append({"airport": row["airport"], "mode": "Express Bus (proposed)", "fare_eur": row["proposed_fare_eur"]})
        chart_data.append({"airport": row["airport"], "mode": "Taxi", "fare_eur": row["taxi_fare_eur"]})
    fig4 = px.bar(pd.DataFrame(chart_data), x="airport", y="fare_eur", color="mode", barmode="group",
                  color_discrete_map={"Express Bus (proposed)": BLUE, "Taxi": RED}, text="fare_eur",
                  labels={"fare_eur": "Fare (EUR)", "airport": "", "mode": ""})
    fig4.update_traces(texttemplate="€%{text:.2f}", textposition="outside")
    fig4.update_layout(height=450, legend_title_text="", margin=dict(t=20, b=40))
    st.plotly_chart(fig4, use_container_width=True)
    st.caption(f"Minimum wage used: EUR {MIN_WAGE_EUR_PER_HOUR}/hour (German federal government, effective 2026).")

# --- Tab 6 ---
with tab6:
    st.header("Methodology & Sources")
    st.markdown(
        "- Passenger data: ADV (German Airports Association) official reporting, 2023-2025.\n"
        "- TEN-T Regulation figures (>12M passengers, 2040 deadline): triangulated from two German news "
        "sources and a Bavarian IHK position paper.\n"
        "- Dortmund/Bremen/FMO/Paderborn fares, distances, travel times: official operator timetables "
        "and Wikipedia, cross-checked against multiple travel-guide sources where official data wasn't available.\n"
        "- Coach operating cost benchmark: German charter-market pricing, used as a plausibility ceiling — "
        "actual modeled costs are set below it, not derived directly from it.\n"
        "- Minimum wage: EUR 13.90/hour, German federal government, effective 2026.\n"
        "- Discount rate: 3%, European Commission Economic Appraisal Vademecum 2021-2027.\n"
        "- Full per-figure source list and confidence level: see `data/raw/business_case_inputs.csv`."
    )
    st.dataframe(inputs)