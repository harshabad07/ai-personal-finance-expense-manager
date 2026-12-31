"""Page 8: Expense Forecasting — Time-based validation comparing baselines & regression."""

import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Expense Forecasting | FinTrack", page_icon="🔮", layout="wide")

from database import db
from ml.forecasting import MIN_MONTHS_REQUIRED, forecast_monthly_expenses
from utils.constants import COLORS
from utils.formatting import format_inr
from utils.ui import render_empty_state, render_kpi_card, render_page_header, require_auth

user = require_auth()
user_id = int(user["user_id"])

render_page_header(
    "Expense Forecasting (Optional ML Module)",
    "Forecast upcoming monthly expenses using chronological walk-forward validation across baseline and regression models.",
)

df = db.get_transactions_df(user_id=user_id)
if df.empty:
    render_empty_state(
        "No Expense History Found",
        f"Record at least {MIN_MONTHS_REQUIRED} distinct months of expenses to enable forecasting.",
    )
    st.stop()

c_h, c_opt = st.columns([1.1, 1.4])
with c_h:
    horizon = st.slider("Forecast Horizon (months ahead)", min_value=1, max_value=6, value=3)
with c_opt:
    excl_incomplete = st.checkbox(
        "Exclude incomplete current month from training/validation",
        value=True,
        help="Prevents partial month-to-date spending from distorting monthly trend models.",
    )

res = forecast_monthly_expenses(df, horizon=horizon, exclude_incomplete_current=excl_incomplete)

if res["status"] != "ok":
    render_empty_state("Forecasting Unavailable — Insufficient History", res["message"])
    st.stop()

hist_df = res["historical_df"]
val_df = res["validation_df"]
fore_df = res["forecast_df"]
comp_df = res["comparison_df"]

st.info(
    "⚠️ **Forecast Uncertainty Disclaimer:** Personal expenses can fluctuate sharply due to emergencies, "
    "travel, or festive spending. Forecasts are **statistical estimates** with uncertainty bands "
    "based on past monthly totals—use them as planning guides, not exact guarantees."
)

k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card("Selected Model", res["best_model"], f"Trained on {res['months_available']} months", "emerald")
with k2:
    render_kpi_card("Next Month Estimate", format_inr(fore_df.iloc[0]["forecast"]), fore_df.iloc[0]["month"], "navy")
with k3:
    render_kpi_card("Validation MAE", format_inr(res["best_mae"]), f"{res['validation_months']} held-out months", "navy")
with k4:
    render_kpi_card("Validation RMSE", format_inr(res["best_rmse"]), "Chronological split", "amber")

st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

# Historical + Validation + Forecast Chart with Uncertainty Band
st.subheader("Historical Expenses vs Forecast with Uncertainty Band")
fig = go.Figure()

# Historical actuals
fig.add_trace(go.Scatter(
    x=hist_df["month"],
    y=hist_df["expenses"],
    mode="lines+markers",
    name="Historical Actuals",
    line=dict(color=COLORS["navy"], width=2.6),
    hovertemplate="%{x}<br>Actual: ₹%{y:,.0f}<extra></extra>",
))

# Walk-forward validation predictions
fig.add_trace(go.Scatter(
    x=val_df["month"],
    y=val_df["predicted"],
    mode="lines+markers",
    name=f"Validation ({res['best_model']})",
    line=dict(color=COLORS["amber"], width=2.0, dash="dot"),
    hovertemplate="%{x}<br>Val Pred: ₹%{y:,.0f}<extra></extra>",
))

# Upper/Lower uncertainty ribbon
fig.add_trace(go.Scatter(
    x=list(fore_df["month"]) + list(fore_df["month"])[::-1],
    y=list(fore_df["upper_bound"]) + list(fore_df["lower_bound"])[::-1],
    fill="toself",
    fillcolor="rgba(14, 159, 110, 0.16)",
    line=dict(color="rgba(255,255,255,0)"),
    hoverinfo="skip",
    name="Uncertainty Range (±RMSE)",
))

# Forecast line
connect_x = [hist_df["month"].iloc[-1]] + list(fore_df["month"])
connect_y = [hist_df["expenses"].iloc[-1]] + list(fore_df["forecast"])
fig.add_trace(go.Scatter(
    x=connect_x,
    y=connect_y,
    mode="lines+markers",
    name="Forecast Estimate",
    line=dict(color=COLORS["emerald"], width=2.8, dash="dash"),
    marker=dict(size=8),
    hovertemplate="%{x}<br>Forecast: ₹%{y:,.0f}<extra></extra>",
))

fig.update_layout(
    height=390,
    plot_bgcolor="#FFFFFF",
    paper_bgcolor="#FFFFFF",
    yaxis=dict(title="Monthly Expenses (₹)", gridcolor="#E2E8F0"),
    xaxis=dict(title="Month"),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
)
st.plotly_chart(fig, use_container_width=True)

# Tables side-by-side
t1, t2 = st.columns([1.0, 1.0])
with t1:
    st.subheader("Upcoming Monthly Forecasts")
    f_disp = fore_df[["month", "forecast", "lower_bound", "upper_bound"]].copy()
    f_disp["Estimated Spend"] = f_disp["forecast"].apply(format_inr)
    f_disp["Lower Bound"] = f_disp["lower_bound"].apply(format_inr)
    f_disp["Upper Bound"] = f_disp["upper_bound"].apply(format_inr)
    st.dataframe(
        f_disp[["month", "Estimated Spend", "Lower Bound", "Upper Bound"]].rename(columns={"month": "Month"}),
        use_container_width=True,
        hide_index=True,
    )

with t2:
    st.subheader("Model Benchmark (Time-Based Validation)")
    st.dataframe(comp_df, use_container_width=True, hide_index=True)
    st.caption("All models are evaluated chronologically using walk-forward validation (zero future leakage).")
