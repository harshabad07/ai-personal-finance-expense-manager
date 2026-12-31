"""Dynamic rule-based personal financial insights generator.

Every single insight is computed dynamically from the authenticated user's real
SQLite records—never hardcoded statistics.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from services import analytics, budget
from utils.constants import MONTH_NAMES
from utils.formatting import format_inr, format_pct


def generate_insights(
    user_id: int,
    month: Optional[int] = None,
    year: Optional[int] = None,
    db_path: Optional[Path] = None,
) -> List[Dict[str, Any]]:
    """Produce prioritized, personalized financial insights with severity levels.

    Each insight dict has: `level` ('info'|'success'|'warning'|'danger'), `title`, `message`.
    """
    insights: List[Dict[str, Any]] = []
    trends = analytics.get_monthly_trends(user_id, db_path=db_path)
    if trends.empty:
        return [
            {
                "level": "info",
                "title": "Start Tracking Your Finances",
                "message": "Add transactions or upload a CSV file to unlock personalized AI insights, savings trends, and budget alerts.",
            }
        ]

    # Determine target month (defaults to user's latest available month)
    if month is None or year is None:
        latest_str = str(trends.iloc[-1]["month"])
        year = int(latest_str[:4])
        month = int(latest_str[5:7])
    period_str = f"{year:04d}-{month:02d}"
    period_label = f"{MONTH_NAMES[month]} {year}"

    # 1. Budget utilization alerts (>=80% warning, >100% exceeded)
    alerts = budget.get_budget_alerts(user_id, month, year, db_path=db_path)
    for alert in alerts[:4]:
        cat = "overall monthly" if alert["category"] == "Overall" else alert["category"]
        if alert["status"] == "Exceeded":
            over_amt = abs(alert["remaining"])
            insights.append({
                "level": "danger",
                "title": f"{alert['category']} Budget Exceeded",
                "message": (
                    f"You have exceeded your {cat} budget for {period_label} "
                    f"({format_pct(alert['utilization_pct'])} used — {format_inr(alert['actual_spent'])} "
                    f"vs {format_inr(alert['monthly_limit'])}, over by {format_inr(over_amt)})."
                ),
            })
        else:
            insights.append({
                "level": "warning",
                "title": f"{alert['category']} Budget Warning",
                "message": (
                    f"You have used {format_pct(alert['utilization_pct'])} of your {cat} budget "
                    f"in {period_label}. {format_inr(alert['remaining'])} remains."
                ),
            })

    # 2. Highest spending category (current month)
    start_d = f"{year:04d}-{month:02d}-01"
    end_d = f"{year:04d}-{month:02d}-31"
    cat_df = analytics.get_category_expenditure(user_id, start_date=start_d, end_date=end_d, db_path=db_path)
    if not cat_df.empty:
        top = cat_df.iloc[0]
        insights.append({
            "level": "info",
            "title": "Top Spending Category",
            "message": (
                f"{top['category']} is your highest spending category in {period_label} "
                f"at {format_inr(top['total_spent'])} ({format_pct(top['share_pct'])} of monthly expenses)."
            ),
        })

    # 3. Month-over-month category changes
    prev_month = month - 1 if month > 1 else 12
    prev_year = year if month > 1 else year - 1
    prev_cat_df = analytics.get_category_expenditure(
        user_id,
        start_date=f"{prev_year:04d}-{prev_month:02d}-01",
        end_date=f"{prev_year:04d}-{prev_month:02d}-31",
        db_path=db_path,
    )
    if not cat_df.empty and not prev_cat_df.empty:
        merged = cat_df.merge(
            prev_cat_df[["category", "total_spent"]].rename(columns={"total_spent": "prev_spent"}),
            on="category",
            how="inner",
        )
        merged = merged[merged["prev_spent"] >= 500].copy()
        if not merged.empty:
            merged["pct_diff"] = (merged["total_spent"] - merged["prev_spent"]) / merged["prev_spent"] * 100.0
            biggest_inc = merged.sort_values("pct_diff", ascending=False).iloc[0]
            if biggest_inc["pct_diff"] >= 10:
                insights.append({
                    "level": "warning",
                    "title": f"{biggest_inc['category']} Expenses Increased",
                    "message": (
                        f"Your {biggest_inc['category']} expenses increased by {format_pct(biggest_inc['pct_diff'])} "
                        f"compared with {MONTH_NAMES[prev_month]} "
                        f"({format_inr(biggest_inc['prev_spent'])} → {format_inr(biggest_inc['total_spent'])})."
                    ),
                })
            biggest_dec = merged.sort_values("pct_diff", ascending=True).iloc[0]
            if biggest_dec["pct_diff"] <= -10:
                insights.append({
                    "level": "success",
                    "title": f"{biggest_dec['category']} Spending Reduced",
                    "message": (
                        f"Nice discipline! Your {biggest_dec['category']} expenses dropped by "
                        f"{format_pct(abs(biggest_dec['pct_diff']))} compared with {MONTH_NAMES[prev_month]}."
                    ),
                })

    # 4. Savings rate comparison vs previous month
    cur_row = trends[trends["month"] == period_str]
    prev_str = f"{prev_year:04d}-{prev_month:02d}"
    prev_row = trends[trends["month"] == prev_str]
    if not cur_row.empty and not prev_row.empty:
        cur_sr = float(cur_row.iloc[0]["savings_rate"])
        prev_sr = float(prev_row.iloc[0]["savings_rate"])
        cur_inc = float(cur_row.iloc[0]["income"])
        if cur_inc > 0:
            diff_sr = cur_sr - prev_sr
            if diff_sr >= 2.0:
                insights.append({
                    "level": "success",
                    "title": "Savings Rate Improved",
                    "message": (
                        f"Your savings rate improved from {format_pct(prev_sr)} in {MONTH_NAMES[prev_month]} "
                        f"to {format_pct(cur_sr)} in {period_label} (+{diff_sr:.1f} percentage points)."
                    ),
                })
            elif diff_sr <= -2.0:
                insights.append({
                    "level": "warning",
                    "title": "Savings Rate Declined",
                    "message": (
                        f"Your savings rate moved from {format_pct(prev_sr)} in {MONTH_NAMES[prev_month]} "
                        f"to {format_pct(cur_sr)} in {period_label} ({diff_sr:.1f} percentage points)."
                    ),
                })
    elif not cur_row.empty and float(cur_row.iloc[0]["income"]) > 0:
        cur_sr = float(cur_row.iloc[0]["savings_rate"])
        lvl = "success" if cur_sr >= 20 else "info"
        insights.append({
            "level": lvl,
            "title": "Current Savings Rate",
            "message": f"You are saving {format_pct(cur_sr)} of your income in {period_label}.",
        })

    # 5. Recurring expenses footprint
    recurring_df = analytics.get_recurring_expenses(user_id, limit=10, db_path=db_path)
    if not recurring_df.empty:
        rec_total = float(recurring_df["avg_amount"].sum())
        insights.append({
            "level": "info",
            "title": "Recurring Monthly Commitments",
            "message": (
                f"Detected {len(recurring_df)} likely recurring expense(s) totaling roughly "
                f"{format_inr(rec_total)} per month."
            ),
        })

    return insights
