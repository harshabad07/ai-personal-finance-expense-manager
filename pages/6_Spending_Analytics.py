"""Page 6: Spending Analytics — Practical SQL Analytics (JOIN, CTE, RANK, LAG, HAVING)."""

import matplotlib.pyplot as plt
import pandas as pd
import plotly.express as px
import seaborn as sns
import streamlit as st

st.set_page_config(page_title="Spending Analytics | FinTrack", page_icon="📈", layout="wide")

from database import db
from services import analytics
from utils.constants import CATEGORY_PALETTE, COLORS, DATASET_PATH
from utils.formatting import format_date_display, format_inr, format_pct
from utils.ui import render_empty_state, render_kpi_card, render_page_header, require_auth

user = require_auth()
user_id = int(user["user_id"])

render_page_header(
    "Spending Analytics (SQL Engine)",
    "Deep-dive analytics computed with live SQLite queries featuring CTEs, window functions (RANK, LAG, SUM OVER), CASE, and HAVING.",
)

bounds = analytics.get_user_date_bounds(user_id)
if bounds is None:
    render_empty_state("No data to analyze", "Add transactions or import a CSV to explore SQL financial analytics.")
    st.stop()

start_d, end_d = bounds
avg_daily = analytics.get_average_daily_expenditure(user_id, start_d, end_d)
top_cats = analytics.get_highest_spending_categories(user_id, start_d, end_d, limit=5)
mom_df = analytics.get_mom_expense_changes(user_id)
recurring_df = analytics.get_recurring_expenses(user_id, limit=15)
high_val_df = analytics.get_highest_value_transactions(user_id, start_d, end_d, limit=10)
pm_df = analytics.get_payment_method_breakdown(user_id, start_d, end_d)

# Summary KPIs
k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card("Avg Active Day Spend", format_inr(avg_daily["avg_active_day_spend"]), f"{avg_daily['active_days']} active spending days", "navy")
with k2:
    render_kpi_card("Avg Calendar Day Spend", format_inr(avg_daily["avg_calendar_day_spend"]), "Across full tracked span", "navy")
with k3:
    render_kpi_card("Highest Single Day", format_inr(avg_daily["max_day_spend"]), "Peak expense day", "crimson")
with k4:
    top_cat_name = top_cats.iloc[0]["category"] if not top_cats.empty else "—"
    render_kpi_card("Top Category", str(top_cat_name), f"{format_inr(top_cats.iloc[0]['total_spent'])}" if not top_cats.empty else "", "emerald")

st.markdown("<div style='height:0.6rem;'></div>", unsafe_allow_html=True)

# Row 1: Top Spending Categories (RANK) & Payment Method Breakdown
c1, c2 = st.columns(2)
with c1:
    st.subheader("Top 5 Spending Categories (`RANK()` Window Function)")
    if not top_cats.empty:
        fig_top = px.bar(
            top_cats,
            x="total_spent",
            y="category",
            orientation="h",
            color="category",
            color_discrete_sequence=CATEGORY_PALETTE,
            text=top_cats["total_spent"].apply(format_inr),
        )
        fig_top.update_layout(
            showlegend=False,
            height=310,
            yaxis=dict(autorange="reversed", title=""),
            xaxis=dict(title="Total Spent (₹)"),
            plot_bgcolor="#FFFFFF",
            margin=dict(l=10, r=20, t=10, b=10),
        )
        st.plotly_chart(fig_top, use_container_width=True)
        st.dataframe(top_cats, use_container_width=True, hide_index=True)

with c2:
    st.subheader("Payment Method Breakdown (`SUM() OVER()`)")
    if not pm_df.empty:
        fig_pm = px.pie(
            pm_df,
            names="payment_method",
            values="total_spent",
            hole=0.5,
            color_discrete_sequence=[COLORS["navy"], COLORS["emerald"], COLORS["navy_light"], COLORS["teal"], "#94A3B8"],
        )
        fig_pm.update_traces(hovertemplate="<b>%{label}</b><br>₹%{value:,.0f} (%{percent})<extra></extra>")
        fig_pm.update_layout(height=310, margin=dict(l=10, r=10, t=10, b=10))
        st.plotly_chart(fig_pm, use_container_width=True)
        st.dataframe(pm_df, use_container_width=True, hide_index=True)

# Row 2: Month-over-Month Expense Changes (LAG Window Function)
st.subheader("Month-over-Month Expense Changes (`CTE + LAG()` Window Function)")
if not mom_df.empty:
    mom_colors = [
        COLORS["crimson"] if (pd.notna(v) and v > 0) else COLORS["emerald"]
        for v in mom_df["mom_pct_change"]
    ]
    fig_mom = px.bar(
        mom_df,
        x="month",
        y="mom_pct_change",
        labels={"month": "Month", "mom_pct_change": "MoM Change (%)"},
    )
    fig_mom.update_traces(marker_color=mom_colors, hovertemplate="%{x}<br>MoM Change: %{y:.1f}%<extra></extra>")
    fig_mom.update_layout(height=280, plot_bgcolor="#FFFFFF", margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig_mom, use_container_width=True)
    disp_mom = mom_df.copy()
    disp_mom["Current (₹)"] = disp_mom["current_expense"].apply(format_inr)
    disp_mom["Previous (₹)"] = disp_mom["previous_expense"].apply(lambda v: format_inr(v) if pd.notna(v) else "—")
    disp_mom["Change (₹)"] = disp_mom["abs_change"].apply(lambda v: format_inr(v) if pd.notna(v) else "—")
    disp_mom["MoM %"] = disp_mom["mom_pct_change"].apply(lambda v: format_pct(v, show_sign=True) if pd.notna(v) else "—")
    st.dataframe(disp_mom[["month", "Current (₹)", "Previous (₹)", "Change (₹)", "MoM %"]], use_container_width=True, hide_index=True)

# Row 3: Recurring Expenses & Highest-Value Transactions
r_col, hv_col = st.columns(2)
with r_col:
    st.subheader("Likely Recurring Expenses (`GROUP BY + HAVING`)")
    if recurring_df.empty:
        st.info("Need at least 2 months of repeated expenses to detect recurring commitments.")
    else:
        r_disp = recurring_df.copy()
        r_disp["Avg Amount"] = r_disp["avg_amount"].apply(format_inr)
        st.dataframe(
            r_disp[["merchant_or_desc", "category", "months_seen", "Avg Amount"]].rename(
                columns={"merchant_or_desc": "Merchant / Description", "category": "Category", "months_seen": "Months"}
            ),
            use_container_width=True,
            hide_index=True,
        )

with hv_col:
    st.subheader("Highest-Value Transactions (`ORDER BY + LIMIT`)")
    if not high_val_df.empty:
        hv_disp = high_val_df.copy()
        hv_disp["Date"] = hv_disp["date"].apply(format_date_display)
        hv_disp["Amount"] = hv_disp["amount"].apply(format_inr)
        st.dataframe(
            hv_disp[["Date", "description", "category", "payment_method", "Amount"]].rename(
                columns={"description": "Description", "category": "Category", "payment_method": "Mode"}
            ),
            use_container_width=True,
            hide_index=True,
        )

# Row 4: Seaborn / Matplotlib Statistical Visualization
st.subheader("Expense Distribution by Category (Seaborn / Matplotlib)")
full_exp = db.get_transactions_df(user_id=user_id, transaction_types=["Expense"])
if len(full_exp) >= 10:
    fig_mpl, ax = plt.subplots(figsize=(10.5, 4.4), facecolor="#FFFFFF")
    order_cats = full_exp.groupby("category")["amount"].median().sort_values(ascending=False).index.tolist()
    sns.boxplot(
        data=full_exp,
        x="category",
        y="amount",
        order=order_cats,
        hue="category",
        palette="crest",
        legend=False,
        ax=ax,
    )
    ax.set_yscale("log")
    ax.set_ylabel("Amount (₹, log scale)", fontsize=9.5)
    ax.set_xlabel("")
    ax.set_title("Expense Spread Across Categories (Log Scale)", fontsize=11.5, fontweight="bold", color="#0F2B46")
    plt.xticks(rotation=30, ha="right", fontsize=8.5)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    plt.tight_layout()
    st.pyplot(fig_mpl)
    plt.close(fig_mpl)

# Expandable SQL Queries Reference
with st.expander("🧾 Inspect Production SQL Queries (`database/queries.sql`)"):
    from pathlib import Path
    q_path = Path(__file__).resolve().parent.parent / "database" / "queries.sql"
    if q_path.exists():
        st.code(q_path.read_text(encoding="utf-8"), language="sql")
