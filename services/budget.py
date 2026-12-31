"""Budget management & utilization service using SQL JOINs and CASE logic."""

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from database import db
from utils.validators import validate_budget_input


def save_budget(
    user_id: int,
    category: str,
    monthly_limit: float,
    month: int,
    year: int,
    db_path: Optional[Path] = None,
) -> Tuple[bool, Optional[int], List[str]]:
    """Validate and upsert a monthly overall or category-wise budget."""
    ok, errors, cleaned = validate_budget_input(category, monthly_limit, month, year)
    if not ok:
        return False, None, errors
    budget_id = db.upsert_budget(
        user_id=user_id,
        category=cleaned["category"],
        monthly_limit=cleaned["monthly_limit"],
        month=cleaned["month"],
        year=cleaned["year"],
        db_path=db_path,
    )
    return True, budget_id, []


def get_budget_utilization(
    user_id: int,
    month: int,
    year: int,
    db_path: Optional[Path] = None,
) -> pd.DataFrame:
    """Compare planned budgets against actual expenses for a given month/year.

    Uses SQL CTEs, LEFT JOIN, CROSS JOIN, and CASE status logic:
      - Exceeded : actual_spent > monthly_limit
      - Warning  : actual_spent >= 80% of monthly_limit
      - On Track : actual_spent < 80% of monthly_limit
    """
    sql = """
        WITH month_spend AS (
            SELECT category, SUM(amount) AS actual_spent
            FROM transactions
            WHERE user_id = ?
              AND transaction_type = 'Expense'
              AND CAST(strftime('%m', date) AS INTEGER) = ?
              AND CAST(strftime('%Y', date) AS INTEGER) = ?
            GROUP BY category
        ),
        overall_spend AS (
            SELECT COALESCE(SUM(actual_spent), 0) AS total_spent
            FROM month_spend
        )
        SELECT
            b.budget_id,
            b.category,
            ROUND(b.monthly_limit, 2) AS monthly_limit,
            ROUND(
                CASE WHEN b.category = 'Overall' THEN os.total_spent
                     ELSE COALESCE(ms.actual_spent, 0) END,
                2
            ) AS actual_spent,
            ROUND(
                b.monthly_limit - CASE WHEN b.category = 'Overall' THEN os.total_spent
                                       ELSE COALESCE(ms.actual_spent, 0) END,
                2
            ) AS remaining,
            ROUND(
                CASE WHEN b.monthly_limit > 0
                     THEN (CASE WHEN b.category = 'Overall' THEN os.total_spent
                                ELSE COALESCE(ms.actual_spent, 0) END * 100.0) / b.monthly_limit
                     ELSE 0 END,
                2
            ) AS utilization_pct,
            CASE
                WHEN (CASE WHEN b.category = 'Overall' THEN os.total_spent
                           ELSE COALESCE(ms.actual_spent, 0) END) > b.monthly_limit
                    THEN 'Exceeded'
                WHEN (CASE WHEN b.category = 'Overall' THEN os.total_spent
                           ELSE COALESCE(ms.actual_spent, 0) END) >= b.monthly_limit * 0.80
                    THEN 'Warning'
                ELSE 'On Track'
            END AS status
        FROM budgets b
        CROSS JOIN overall_spend os
        LEFT JOIN month_spend ms
            ON b.category = ms.category
        WHERE b.user_id = ?
          AND b.month = ?
          AND b.year = ?
        ORDER BY
            CASE WHEN b.category = 'Overall' THEN 0 ELSE 1 END,
            utilization_pct DESC
    """
    return db.fetch_df(
        sql,
        (int(user_id), int(month), int(year), int(user_id), int(month), int(year)),
        db_path=db_path,
    )


def get_budget_alerts(user_id: int, month: int, year: int, db_path: Optional[Path] = None) -> List[Dict[str, Any]]:
    """Return structured warning (≥80%) and exceeded (>100%) budget alerts."""
    util_df = get_budget_utilization(user_id, month, year, db_path=db_path)
    if util_df.empty:
        return []
    alerts: List[Dict[str, Any]] = []
    for _, row in util_df.iterrows():
        status = str(row["status"])
        if status in ("Exceeded", "Warning"):
            alerts.append({
                "category": str(row["category"]),
                "status": status,
                "utilization_pct": float(row["utilization_pct"]),
                "actual_spent": float(row["actual_spent"]),
                "monthly_limit": float(row["monthly_limit"]),
                "remaining": float(row["remaining"]),
            })
    return alerts


def copy_budgets_from_previous_month(
    user_id: int,
    target_month: int,
    target_year: int,
    db_path: Optional[Path] = None,
) -> int:
    """Copy budget limits from the immediately preceding month."""
    prev_month = target_month - 1 if target_month > 1 else 12
    prev_year = target_year if target_month > 1 else target_year - 1
    prev_df = db.get_budgets_df(user_id, month=prev_month, year=prev_year, db_path=db_path)
    if prev_df.empty:
        return 0
    count = 0
    for _, row in prev_df.iterrows():
        db.upsert_budget(
            user_id=user_id,
            category=str(row["category"]),
            monthly_limit=float(row["monthly_limit"]),
            month=target_month,
            year=target_year,
            db_path=db_path,
        )
        count += 1
    return count
