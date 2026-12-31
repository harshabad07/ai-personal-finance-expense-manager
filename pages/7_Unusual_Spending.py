"""Page 7: Unusual Spending Detection — Isolation Forest with Explanations."""

import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Unusual Spending Detection | FinTrack", page_icon="🛡️", layout="wide")

from database import db
from ml.anomaly_detection import MIN_EXPENSES_REQUIRED, detect_unusual_spending
from utils.constants import COLORS
from utils.formatting import format_date_display, format_inr
from utils.ui import render_empty_state, render_insight_card, render_kpi_card, render_page_header, require_auth

user = require_auth()
user_id = int(user["user_id"])

render_page_header(
    "Unusual Spending Detection",
    "Behavioral anomaly detection powered by Isolation Forest. Highlights potentially unusual expenses for review.",
)

st.info(
    "**Important Notice:** Flagged transactions indicate **unusual spending behavior** relative to your "
    "own historical baseline (amount, 7-day frequency, category ratio, day of week, and deviation). "
    "They are **NOT** confirmed fraud."
)

df = db.get_transactions_df(user_id=user_id)
if df.empty:
    render_empty_state(
        "No Transactions Available",
        f"Add at least {MIN_EXPENSES_REQUIRED} expense transactions to enable Isolation Forest detection.",
    )
    st.stop()

c_slider, c_info = st.columns([1.2, 2.0])
with c_slider:
    contamination_pct = st.slider(
        "Sensitivity (Expected % of unusual expenses)",
        min_value=1,
        max_value=15,
        value=5,
        step=1,
        help="Higher sensitivity flags more borderline transactions; 4%–6% is recommended.",
    )
with c_info:
    st.caption(
        "**Features analyzed:** Log transaction amount • 7-day spending frequency • "
        "Expense category • Leave-one-out category average ratio • Historical average spend • "
        "Day of week • Robust deviation from category pattern."
    )

result = detect_unusual_spending(df, contamination=contamination_pct / 100.0)
if result["status"] != "ok":
    render_empty_state("Insufficient Transaction History", result["message"])
    st.stop()

flagged_df = result["flagged_df"]
scored_df = result["scored_df"]

k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card("Expenses Analyzed", f"{result['total_checked']:,}", "Isolation Forest (200 trees)", "navy")
with k2:
    render_kpi_card("Flagged as Unusual", f"{result['flagged_count']:,}", f"{contamination_pct}% sensitivity", "amber" if result["flagged_count"] > 0 else "emerald")
with k3:
    flagged_total = float(flagged_df["amount"].sum()) if not flagged_df.empty else 0.0
    render_kpi_card("Flagged Volume", format_inr(flagged_total), "Total amount to review", "crimson" if flagged_total > 0 else "emerald")
with k4:
    top_score = float(flagged_df["anomaly_score"].max()) if not flagged_df.empty else 0.0
    render_kpi_card("Peak Deviation Score", f"{top_score:.1f} / 100", "Higher = more unusual", "navy")

st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

# Interactive Scatter Plot: Normal vs Unusual Spending
st.subheader("Spending Pattern vs Anomaly Score")
plot_df = scored_df.copy()
plot_df["Status"] = plot_df["is_unusual"].map({True: "Potentially Unusual", False: "Normal Pattern"})
fig = px.scatter(
    plot_df,
    x="date_dt",
    y="amount",
    color="Status",
    size="anomaly_score",
    color_discrete_map={"Normal Pattern": COLORS["emerald"], "Potentially Unusual": COLORS["crimson"]},
    hover_data={"description": True, "category": True, "payment_method": True, "anomaly_score": True, "date_dt": False},
    labels={"date_dt": "Date", "amount": "Amount (₹)", "anomaly_score": "Deviation Score"},
)
fig.update_layout(
    height=370,
    plot_bgcolor="#FFFFFF",
    yaxis=dict(gridcolor="#E2E8F0", title="Transaction Amount (₹)"),
    xaxis=dict(title=""),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
)
st.plotly_chart(fig, use_container_width=True)

# Detailed Explanations
st.subheader("Flagged Transactions with Plain-English Explanations")
if flagged_df.empty:
    st.success("No expenses exceeded the current unusual-spending threshold.")
else:
    for _, row in flagged_df.iterrows():
        lvl = "danger" if row["review_level"] == "High Deviation" else "warning"
        render_insight_card(
            lvl,
            f"{format_inr(row['amount'], 2)} • {row['description']} ({row['category']}) — {format_date_display(row['date'])} | Score: {row['anomaly_score']:.1f}/100 ({row['review_level']})",
            f"{row['explanation']}  [Payment: {row['payment_method']}]",
        )

    st.markdown("#### Summary Table")
    tbl = flagged_df.copy()
    tbl["Date"] = tbl["date"].apply(format_date_display)
    tbl["Amount (₹)"] = tbl["amount"].apply(lambda v: format_inr(v, 2))
    st.dataframe(
        tbl[["Date", "description", "category", "payment_method", "Amount (₹)", "anomaly_score", "review_level", "explanation"]].rename(
            columns={
                "description": "Description",
                "category": "Category",
                "payment_method": "Mode",
                "anomaly_score": "Score (0–100)",
                "review_level": "Level",
                "explanation": "Explanation",
            }
        ),
        use_container_width=True,
        hide_index=True,
    )
