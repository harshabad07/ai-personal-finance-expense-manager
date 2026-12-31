"""Page 1: Overview Dashboard — KPIs, interactive Plotly charts, budgets & insights."""

from datetime import date, timedelta

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Overview Dashboard | FinTrack", page_icon="📊", layout="wide")

from database import db
from ml.anomaly_detection import detect_unusual_spending
from services import analytics, budget, insights
from utils.constants import (
    ALL_CATEGORIES,
    CATEGORY_PALETTE,
    COLORS,
    MONTH_NAMES,
    PAYMENT_METHODS,
    TRANSACTION_TYPES,
)
from utils.formatting import format_date_display, format_inr, format_pct
from utils.ui import (
    render_empty_state,
    render_insight_card,
    render_kpi_card,
    render_page_header,
    require_auth,
)

user = require_auth()
user_id = int(user["user_id"])

render_page_header(
    "Overview Dashboard",
    "Track your income, expenses, savings rate, budget health, and dynamic AI insights in INR (₹).",
)

# Check if user has any transactions
bounds = analytics.get_user_date_bounds(user_id)
if bounds is None:
    render_empty_state(
        "Welcome to FinTrack — No Transactions Yet",
        "Add your first transaction or import a CSV file to bring your personal finance dashboard to life.",
    )
    c1, c2 = st.columns(2)
    with c1:
        if st.button("➕ Add First Transaction", type="primary", use_container_width=True):
            st.switch_page("pages/3_Add_Transaction.py")
    with c2:
        if st.button("📁 Import CSV Transactions", use_container_width=True):
            st.switch_page("pages/2_Transactions.py")
    st.stop()

min_d = date.fromisoformat(bounds[0])
max_d = date.fromisoformat(bounds[1])
default_start = max(min_d, max_d - timedelta(days=365))

# Filter bar
with st.expander("🔎 Filter Dashboard", expanded=True):
    f1, f2, f3, f4 = st.columns([1.4, 1.0, 1.3, 1.2])
    with f1:
        date_range = st.date_input(
            "Date Range",
            value=(default_start, max_d),
            min_value=min_d,
            max_value=max(max_d, date.today()),
        )
    with f2:
        sel_types = st.multiselect("Transaction Type", TRANSACTION_TYPES, default=TRANSACTION_TYPES)
    with f3:
        sel_cats = st.multiselect("Category", ALL_CATEGORIES, default=[])
    with f4:
        sel_pms = st.multiselect("Payment Method", PAYMENT_METHODS, default=[])

if isinstance(date_range, (list, tuple)) and len(date_range) == 2:
    start_str, end_str = date_range[0].isoformat(), date_range[1].isoformat()
else:
    start_str, end_str = min_d.isoformat(), max_d.isoformat()

tx_types_filter = sel_types if sel_types else TRANSACTION_TYPES
cats_filter = sel_cats if sel_cats else None
pms_filter = sel_pms if sel_pms else None

# Fetch SQL summary and filtered dataframe
summary = analytics.get_financial_summary(
    user_id, start_str, end_str, tx_types_filter, cats_filter, pms_filter
)
filtered_df = db.get_transactions_df(
    user_id, start_str, end_str, tx_types_filter, cats_filter, pms_filter
)

# Row 1: KPI Cards
k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card("Total Income", format_inr(summary["total_income"]), f"{start_str} to {end_str}", "emerald")
with k2:
    render_kpi_card("Total Expenses", format_inr(summary["total_expenses"]), f"{summary['tx_count']} total transactions", "crimson")
with k3:
    sav_accent = "emerald" if summary["net_savings"] >= 0 else "crimson"
    render_kpi_card("Net Savings", format_inr(summary["net_savings"]), "Income minus expenses", sav_accent)
with k4:
    sr_accent = "emerald" if summary["savings_rate"] >= 20 else ("amber" if summary["savings_rate"] >= 0 else "crimson")
    render_kpi_card("Savings Rate", format_pct(summary["savings_rate"]), "Target benchmark: ≥ 20%", sr_accent)

st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)

if filtered_df.empty:
    render_empty_state(
        "No matching transactions",
        "Try widening your date range or clearing some category/payment method filters.",
    )
    st.stop()

# Fetch chart series
monthly_df = analytics.get_monthly_trends(user_id, start_str, end_str, cats_filter, pms_filter)
cat_df = analytics.get_category_expenditure(user_id, start_str, end_str, cats_filter, pms_filter)
daily_df = analytics.get_daily_spending_series(user_id, start_str, end_str, cats_filter, pms_filter)

# Row 2: Monthly Income vs Expense & Category Donut
c_left, c_right = st.columns([1.35, 1.0])
with c_left:
    st.subheader("Monthly Income vs Expenses")
    if not monthly_df.empty:
        fig_bar = go.Figure()
        fig_bar.add_trace(go.Bar(
            x=monthly_df["month"],
            y=monthly_df["income"],
            name="Income",
            marker_color=COLORS["emerald"],
            hovertemplate="%{x}<br>Income: ₹%{y:,.0f}<extra></extra>",
        ))
        fig_bar.add_trace(go.Bar(
            x=monthly_df["month"],
            y=monthly_df["expenses"],
            name="Expenses",
            marker_color=COLORS["navy"],
            hovertemplate="%{x}<br>Expenses: ₹%{y:,.0f}<extra></extra>",
        ))
        fig_bar.update_layout(
            barmode="group",
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            height=340,
            margin=dict(l=10, r=10, t=20, b=10),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
            yaxis=dict(title="Amount (₹)", gridcolor="#E2E8F0"),
            xaxis=dict(title=""),
        )
        st.plotly_chart(fig_bar, use_container_width=True)
    else:
        st.info("No monthly income/expense data in this range.")

with c_right:
    st.subheader("Category-Wise Expenses")
    if not cat_df.empty:
        fig_donut = px.pie(
            cat_df,
            names="category",
            values="total_spent",
            hole=0.55,
            color_discrete_sequence=CATEGORY_PALETTE,
        )
        fig_donut.update_traces(
            textposition="inside",
            textinfo="percent",
            hovertemplate="<b>%{label}</b><br>₹%{value:,.0f} (%{percent})<extra></extra>",
        )
        fig_donut.update_layout(
            height=340,
            margin=dict(l=10, r=10, t=20, b=10),
            showlegend=True,
            legend=dict(font=dict(size=11)),
        )
        st.plotly_chart(fig_donut, use_container_width=True)
    else:
        st.info("No expense transactions in this filter selection.")

# Row 3: Spending Trend Line & Savings Trend Chart
c_trend1, c_trend2 = st.columns(2)
with c_trend1:
    st.subheader("Spending Trend")
    if not monthly_df.empty:
        fig_spend = px.line(
            monthly_df,
            x="month",
            y="expenses",
            markers=True,
            color_discrete_sequence=[COLORS["navy"]],
        )
        fig_spend.update_traces(
            fill="tozeroy",
            fillcolor="rgba(15, 43, 70, 0.08)",
            hovertemplate="%{x}<br>Expenses: ₹%{y:,.0f}<extra></extra>",
        )
        fig_spend.update_layout(
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            height=290,
            margin=dict(l=10, r=10, t=15, b=10),
            yaxis=dict(title="Expenses (₹)", gridcolor="#E2E8F0"),
            xaxis=dict(title=""),
        )
        st.plotly_chart(fig_spend, use_container_width=True)

with c_trend2:
    st.subheader("Savings Trend")
    if not monthly_df.empty:
        fig_sav = go.Figure()
        bar_colors = [COLORS["emerald"] if v >= 0 else COLORS["crimson"] for v in monthly_df["net_savings"]]
        fig_sav.add_trace(go.Bar(
            x=monthly_df["month"],
            y=monthly_df["net_savings"],
            name="Net Savings (₹)",
            marker_color=bar_colors,
            hovertemplate="%{x}<br>Net Savings: ₹%{y:,.0f}<extra></extra>",
        ))
        fig_sav.add_trace(go.Scatter(
            x=monthly_df["month"],
            y=monthly_df["savings_rate"],
            name="Savings Rate (%)",
            yaxis="y2",
            mode="lines+markers",
            line=dict(color=COLORS["amber"], width=2.2),
            hovertemplate="%{x}<br>Savings Rate: %{y:.1f}%<extra></extra>",
        ))
        fig_sav.update_layout(
            plot_bgcolor="#FFFFFF",
            paper_bgcolor="#FFFFFF",
            height=290,
            margin=dict(l=10, r=10, t=15, b=10),
            yaxis=dict(title="Net Savings (₹)", gridcolor="#E2E8F0"),
            yaxis2=dict(title="Rate (%)", overlaying="y", side="right", showgrid=False),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(fig_sav, use_container_width=True)

# Row 4: Daily Spending Heatmap & Budget Utilization Progress Bars
h_col, b_col = st.columns([1.25, 1.0])
with h_col:
    st.subheader("Daily Spending Heatmap (Day × Week)")
    if not daily_df.empty:
        hm = daily_df.copy()
        hm["dt"] = pd.to_datetime(hm["date"])
        hm["weekday"] = hm["dt"].dt.day_name()
        hm["month_label"] = hm["dt"].dt.strftime("%Y-%m")
        day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        pivot = hm.pivot_table(
            index="weekday",
            columns="month_label",
            values="total_spent",
            aggfunc="mean",
            fill_value=0,
        ).reindex([d for d in day_order if d in hm["weekday"].unique()])
        fig_hm = px.imshow(
            pivot,
            color_continuous_scale=["#F4F7FA", "#A7F3D0", "#0E9F6E", "#0F2B46"],
            aspect="auto",
            labels=dict(x="Month", y="Day of Week", color="Avg Spend (₹)"),
        )
        fig_hm.update_layout(height=300, margin=dict(l=10, r=10, t=15, b=10))
        st.plotly_chart(fig_hm, use_container_width=True)
    else:
        st.info("Not enough daily expense data to render heatmap.")

with b_col:
    # Use the latest month inside the filtered range for budget tracking
    ref_dt = pd.to_datetime(end_str)
    b_month, b_year = int(ref_dt.month), int(ref_dt.year)
    st.subheader(f"Budget Utilization — {MONTH_NAMES[b_month]} {b_year}")
    util_df = budget.get_budget_utilization(user_id, b_month, b_year)
    if util_df.empty:
        st.info(f"No budgets configured for {MONTH_NAMES[b_month]} {b_year}.")
        if st.button("Set Up Monthly Budgets", key="dash_go_budget"):
            st.switch_page("pages/4_Budget_Planner.py")
    else:
        for _, row in util_df.head(6).iterrows():
            pct = float(row["utilization_pct"])
            status = str(row["status"])
            badge = "🔴 Exceeded" if status == "Exceeded" else ("🟠 Warning" if status == "Warning" else "🟢 On Track")
            st.markdown(
                f"<div style='display:flex; justify-content:space-between; font-size:0.85rem; margin-top:0.4rem;'>"
                f"<strong>{row['category']}</strong>"
                f"<span>{format_inr(row['actual_spent'])} / {format_inr(row['monthly_limit'])} ({format_pct(pct)}) • {badge}</span>"
                f"</div>",
                unsafe_allow_html=True,
            )
            st.progress(min(max(pct / 100.0, 0.0), 1.0))

# Row 5: Personalized Dynamic Insights & Unusual Spending Alerts
i_col, a_col = st.columns([1.15, 1.0])
with i_col:
    st.subheader("💡 Intelligent Financial Insights")
    ref_dt = pd.to_datetime(end_str)
    dyn_insights = insights.generate_insights(user_id, int(ref_dt.month), int(ref_dt.year))
    for ins in dyn_insights[:5]:
        render_insight_card(ins["level"], ins["title"], ins["message"])

with a_col:
    st.subheader("🛡️ Unusual Spending Alerts")
    full_user_df = db.get_transactions_df(user_id)
    anomaly_res = detect_unusual_spending(full_user_df, contamination=0.05)
    if anomaly_res["status"] != "ok":
        st.info(anomaly_res["message"])
    elif anomaly_res["flagged_count"] == 0:
        st.success("No unusual spending spikes detected in your recent history.")
    else:
        st.caption("Potentially unusual transactions flagged by Isolation Forest (not confirmed fraud).")
        flagged_top = anomaly_res["flagged_df"].head(4)
        for _, row in flagged_top.iterrows():
            render_insight_card(
                "warning",
                f"{row['category']} — {format_inr(row['amount'])} ({format_date_display(row['date'])})",
                f"{row['description']} — {row['explanation']}",
            )
        if st.button("View All Flagged Transactions", use_container_width=True):
            st.switch_page("pages/7_Unusual_Spending.py")

# Row 6: Recent Transactions Table
st.subheader("Recent Transactions")
recent = filtered_df.head(12).copy()
recent["Date"] = recent["date"].apply(format_date_display)
recent["Amount (₹)"] = recent["amount"].apply(lambda v: format_inr(v, decimals=2))
st.dataframe(
    recent[["Date", "description", "merchant", "category", "transaction_type", "payment_method", "Amount (₹)"]].rename(
        columns={
            "description": "Description",
            "merchant": "Merchant",
            "category": "Category",
            "transaction_type": "Type",
            "payment_method": "Payment Mode",
        }
    ),
    use_container_width=True,
    hide_index=True,
)
