"""Page 4: Budget Planner — Monthly overall & category limits with 80%/100% alerts."""

from datetime import date

import plotly.graph_objects as go
import streamlit as st

st.set_page_config(page_title="Budget Planner | FinTrack", page_icon="🎯", layout="wide")

from database import db
from services import analytics, budget
from utils.constants import BUDGET_OVERALL_KEY, COLORS, EXPENSE_CATEGORIES, MONTH_NAMES
from utils.formatting import format_inr, format_pct
from utils.ui import render_empty_state, render_insight_card, render_kpi_card, render_page_header, require_auth

user = require_auth()
user_id = int(user["user_id"])

render_page_header(
    "Budget Planner",
    "Set monthly overall and category-wise spending limits. Automatic alerts trigger at 80% warning and >100% exceeded.",
)

# Default to user's latest transaction month if available, else today
bounds = analytics.get_user_date_bounds(user_id)
default_dt = date.fromisoformat(bounds[1]) if bounds else date.today()

p1, p2, p3 = st.columns([1.0, 0.8, 1.2])
with p1:
    sel_month = st.selectbox("Month", list(range(1, 13)), index=default_dt.month - 1, format_func=lambda m: MONTH_NAMES[m])
with p2:
    year_options = list(range(2024, 2030))
    yr_idx = year_options.index(default_dt.year) if default_dt.year in year_options else 2
    sel_year = st.selectbox("Year", year_options, index=yr_idx)
with p3:
    st.write("")
    st.write("")
    if st.button("📋 Copy Limits from Previous Month", use_container_width=True):
        copied = budget.copy_budgets_from_previous_month(user_id, sel_month, sel_year)
        if copied > 0:
            st.success(f"Copied {copied} budget limit(s) into {MONTH_NAMES[sel_month]} {sel_year}.")
            st.rerun()
        else:
            st.warning("No budgets found in the previous month to copy.")

# Add / Update Budget Form
with st.expander("➕ Set or Update a Budget Limit", expanded=True):
    with st.form("budget_form"):
        b1, b2, b3 = st.columns([1.4, 1.1, 0.9])
        with b1:
            b_cat = st.selectbox("Category", [BUDGET_OVERALL_KEY] + EXPENSE_CATEGORIES)
        with b2:
            b_limit = st.number_input("Monthly Limit (₹)", min_value=100.0, value=5000.0, step=500.0)
        with b3:
            st.write("")
            save_btn = st.form_submit_button("Save Budget", type="primary", use_container_width=True)
        if save_btn:
            ok, _, errs = budget.save_budget(user_id, b_cat, b_limit, sel_month, sel_year)
            if ok:
                st.success(f"Saved {b_cat} budget ({format_inr(b_limit)}) for {MONTH_NAMES[sel_month]} {sel_year}.")
                st.rerun()
            else:
                for e in errs:
                    st.error(e)

util_df = budget.get_budget_utilization(user_id, sel_month, sel_year)
if util_df.empty:
    render_empty_state(
        f"No Budgets Set for {MONTH_NAMES[sel_month]} {sel_year}",
        "Use the form above or copy limits from the previous month to start tracking utilization.",
    )
    st.stop()

# Active Alerts
alerts = budget.get_budget_alerts(user_id, sel_month, sel_year)
if alerts:
    st.subheader(f"Active Alerts ({len(alerts)})")
    for al in alerts:
        lvl = "danger" if al["status"] == "Exceeded" else "warning"
        msg = (
            f"Spent {format_inr(al['actual_spent'])} of {format_inr(al['monthly_limit'])} "
            f"({format_pct(al['utilization_pct'])})."
        )
        if al["remaining"] < 0:
            msg += f" Over budget by {format_inr(abs(al['remaining']))}."
        else:
            msg += f" Remaining: {format_inr(al['remaining'])}."
        render_insight_card(lvl, f"{al['category']} — {al['status']}", msg)

# KPI Summary Row
overall_row = util_df[util_df["category"] == BUDGET_OVERALL_KEY]
cat_only_df = util_df[util_df["category"] != BUDGET_OVERALL_KEY].copy()

if not overall_row.empty:
    ov = overall_row.iloc[0]
    total_lim, total_act, total_rem, total_pct = float(ov["monthly_limit"]), float(ov["actual_spent"]), float(ov["remaining"]), float(ov["utilization_pct"])
else:
    total_lim = float(cat_only_df["monthly_limit"].sum())
    total_act = float(cat_only_df["actual_spent"].sum())
    total_rem = total_lim - total_act
    total_pct = (total_act / total_lim * 100.0) if total_lim > 0 else 0.0

k1, k2, k3, k4 = st.columns(4)
with k1:
    render_kpi_card("Planned Budget", format_inr(total_lim), f"{MONTH_NAMES[sel_month]} {sel_year}", "navy")
with k2:
    render_kpi_card("Actual Spent", format_inr(total_act), f"{len(cat_only_df)} category limits", "crimson" if total_act > total_lim else "navy")
with k3:
    render_kpi_card("Remaining", format_inr(total_rem), "Over budget" if total_rem < 0 else "Safe cushion", "emerald" if total_rem >= 0 else "crimson")
with k4:
    acc = "crimson" if total_pct > 100 else ("amber" if total_pct >= 80 else "emerald")
    render_kpi_card("Utilization", format_pct(total_pct), "Warning at 80%", acc)

st.markdown("<div style='height:0.5rem;'></div>", unsafe_allow_html=True)

# Chart: Planned vs Actual
if not cat_only_df.empty:
    st.subheader("Actual Expenses vs Planned Budget (Category-Wise)")
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=cat_only_df["category"],
        y=cat_only_df["monthly_limit"],
        name="Planned Budget",
        marker_color="#94A3B8",
        hovertemplate="%{x}<br>Planned: ₹%{y:,.0f}<extra></extra>",
    ))
    actual_colors = [
        COLORS["crimson"] if s == "Exceeded" else (COLORS["amber"] if s == "Warning" else COLORS["emerald"])
        for s in cat_only_df["status"]
    ]
    fig.add_trace(go.Bar(
        x=cat_only_df["category"],
        y=cat_only_df["actual_spent"],
        name="Actual Spent",
        marker_color=actual_colors,
        hovertemplate="%{x}<br>Actual: ₹%{y:,.0f}<extra></extra>",
    ))
    fig.update_layout(
        barmode="group",
        plot_bgcolor="#FFFFFF",
        paper_bgcolor="#FFFFFF",
        height=360,
        margin=dict(l=10, r=10, t=20, b=30),
        yaxis=dict(title="Amount (₹)", gridcolor="#E2E8F0"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    st.plotly_chart(fig, use_container_width=True)

# Detailed progress cards & delete control
st.subheader("Budget Utilization Breakdown")
for _, row in util_df.iterrows():
    c_info, c_del = st.columns([5.2, 0.8])
    with c_info:
        pct = float(row["utilization_pct"])
        status = str(row["status"])
        tag = "🔴 Exceeded" if status == "Exceeded" else ("🟠 Warning (≥80%)" if status == "Warning" else "🟢 On Track")
        rem_txt = f"Remaining: {format_inr(row['remaining'])}" if row["remaining"] >= 0 else f"Over by: {format_inr(abs(row['remaining']))}"
        st.markdown(
            f"<div style='display:flex; justify-content:space-between; font-size:0.9rem; margin-top:0.45rem;'>"
            f"<strong>{row['category']}</strong>"
            f"<span>{format_inr(row['actual_spent'])} / {format_inr(row['monthly_limit'])} ({format_pct(pct)}) • {rem_txt} • {tag}</span>"
            f"</div>",
            unsafe_allow_html=True,
        )
        st.progress(min(max(pct / 100.0, 0.0), 1.0))
    with c_del:
        st.write("")
        if st.button("🗑️", key=f"del_budget_{int(row['budget_id'])}", help=f"Remove {row['category']} budget"):
            db.delete_budget(user_id, int(row["budget_id"]))
            st.rerun()
