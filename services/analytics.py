"""SQL-driven financial analytics service for FinTrack.

Executes parameterized SQLite queries demonstrating JOIN, GROUP BY, ORDER BY,
aggregate functions, CASE expressions, CTEs, and Window Functions (LAG, RANK, SUM OVER).
"""

from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from database import db


def _build_filter_clause(
    user_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    transaction_types: Optional[List[str]] = None,
    categories: Optional[List[str]] = None,
    payment_methods: Optional[List[str]] = None,
) -> tuple[str, List[Any]]:
    clauses = ["user_id = ?"]
    params: List[Any] = [int(user_id)]
    if start_date:
        clauses.append("date >= ?")
        params.append(start_date)
    if end_date:
        clauses.append("date <= ?")
        params.append(end_date)
    if transaction_types:
        clauses.append(f"transaction_type IN ({','.join('?' for _ in transaction_types)})")
        params.extend(transaction_types)
    if categories:
        clauses.append(f"category IN ({','.join('?' for _ in categories)})")
        params.extend(categories)
    if payment_methods:
        clauses.append(f"payment_method IN ({','.join('?' for _ in payment_methods)})")
        params.extend(payment_methods)
    return " AND ".join(clauses), params


def get_financial_summary(
    user_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    transaction_types: Optional[List[str]] = None,
    categories: Optional[List[str]] = None,
    payment_methods: Optional[List[str]] = None,
    db_path: Optional[Path] = None,
) -> Dict[str, float]:
    """Calculate total income, total expenses, net savings, and savings rate via SQL."""
    where_sql, params = _build_filter_clause(
        user_id, start_date, end_date, transaction_types, categories, payment_methods
    )
    sql = f"""
        SELECT
            COALESCE(SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END), 0) AS total_income,
            COALESCE(SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END), 0) AS total_expenses,
            COALESCE(SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE -amount END), 0) AS net_savings,
            COUNT(*) AS tx_count,
            CASE
                WHEN SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END) > 0
                THEN ROUND(
                    (SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE -amount END) * 100.0)
                    / SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END),
                    2
                )
                ELSE 0
            END AS savings_rate
        FROM transactions
        WHERE {where_sql}
    """
    df = db.fetch_df(sql, tuple(params), db_path=db_path)
    row = df.iloc[0]
    return {
        "total_income": float(row["total_income"]),
        "total_expenses": float(row["total_expenses"]),
        "net_savings": float(row["net_savings"]),
        "savings_rate": float(row["savings_rate"]),
        "tx_count": int(row["tx_count"]),
    }


def get_monthly_trends(
    user_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    categories: Optional[List[str]] = None,
    payment_methods: Optional[List[str]] = None,
    db_path: Optional[Path] = None,
) -> pd.DataFrame:
    """Monthly income, expenses, net savings, and savings rate using a CTE."""
    where_sql, params = _build_filter_clause(
        user_id, start_date, end_date, None, categories, payment_methods
    )
    sql = f"""
        WITH monthly_totals AS (
            SELECT
                strftime('%Y-%m', date) AS month,
                SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END) AS income,
                SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END) AS expenses
            FROM transactions
            WHERE {where_sql}
            GROUP BY strftime('%Y-%m', date)
        )
        SELECT
            month,
            ROUND(income, 2) AS income,
            ROUND(expenses, 2) AS expenses,
            ROUND(income - expenses, 2) AS net_savings,
            CASE
                WHEN income > 0 THEN ROUND(((income - expenses) * 100.0) / income, 2)
                ELSE 0
            END AS savings_rate
        FROM monthly_totals
        ORDER BY month ASC
    """
    return db.fetch_df(sql, tuple(params), db_path=db_path)


def get_category_expenditure(
    user_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    categories: Optional[List[str]] = None,
    payment_methods: Optional[List[str]] = None,
    db_path: Optional[Path] = None,
) -> pd.DataFrame:
    """Category-wise expenditure with share % (SUM OVER window function)."""
    where_sql, params = _build_filter_clause(
        user_id, start_date, end_date, ["Expense"], categories, payment_methods
    )
    sql = f"""
        SELECT
            category,
            COUNT(*) AS tx_count,
            ROUND(SUM(amount), 2) AS total_spent,
            ROUND(AVG(amount), 2) AS avg_amount,
            ROUND(SUM(amount) * 100.0 / SUM(SUM(amount)) OVER (), 2) AS share_pct
        FROM transactions
        WHERE {where_sql}
        GROUP BY category
        ORDER BY total_spent DESC
    """
    return db.fetch_df(sql, tuple(params), db_path=db_path)


def get_highest_spending_categories(
    user_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = 5,
    db_path: Optional[Path] = None,
) -> pd.DataFrame:
    """Top spending categories ranked using the RANK() window function."""
    where_sql, params = _build_filter_clause(user_id, start_date, end_date, ["Expense"])
    params.append(int(limit))
    sql = f"""
        WITH cat_spend AS (
            SELECT category, SUM(amount) AS total_spent, COUNT(*) AS tx_count
            FROM transactions
            WHERE {where_sql}
            GROUP BY category
        )
        SELECT
            RANK() OVER (ORDER BY total_spent DESC) AS spend_rank,
            category,
            ROUND(total_spent, 2) AS total_spent,
            tx_count
        FROM cat_spend
        ORDER BY spend_rank ASC
        LIMIT ?
    """
    return db.fetch_df(sql, tuple(params), db_path=db_path)


def get_average_daily_expenditure(
    user_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> Dict[str, float]:
    """Compute average daily spend across active days and calendar span."""
    where_sql, params = _build_filter_clause(user_id, start_date, end_date, ["Expense"])
    sql = f"""
        WITH daily_expenses AS (
            SELECT date, SUM(amount) AS day_total
            FROM transactions
            WHERE {where_sql}
            GROUP BY date
        )
        SELECT
            ROUND(COALESCE(AVG(day_total), 0), 2) AS avg_active_day_spend,
            ROUND(COALESCE(MAX(day_total), 0), 2) AS max_day_spend,
            COUNT(*) AS active_days,
            ROUND(COALESCE(SUM(day_total), 0), 2) AS total_spent,
            MIN(date) AS min_date,
            MAX(date) AS max_date
        FROM daily_expenses
    """
    df = db.fetch_df(sql, tuple(params), db_path=db_path)
    row = df.iloc[0]
    avg_calendar = 0.0
    if pd.notna(row["min_date"]) and pd.notna(row["max_date"]):
        span_days = (pd.to_datetime(row["max_date"]) - pd.to_datetime(row["min_date"])).days + 1
        avg_calendar = float(row["total_spent"]) / max(span_days, 1)
    return {
        "avg_active_day_spend": float(row["avg_active_day_spend"]),
        "avg_calendar_day_spend": round(avg_calendar, 2),
        "max_day_spend": float(row["max_day_spend"]),
        "active_days": int(row["active_days"]),
    }


def get_mom_expense_changes(user_id: int, db_path: Optional[Path] = None) -> pd.DataFrame:
    """Month-over-month expense delta using CTE + LAG() window function."""
    sql = """
        WITH monthly_exp AS (
            SELECT strftime('%Y-%m', date) AS month, SUM(amount) AS total_expense
            FROM transactions
            WHERE user_id = ? AND transaction_type = 'Expense'
            GROUP BY strftime('%Y-%m', date)
        )
        SELECT
            month,
            ROUND(total_expense, 2) AS current_expense,
            ROUND(LAG(total_expense) OVER (ORDER BY month), 2) AS previous_expense,
            ROUND(total_expense - LAG(total_expense) OVER (ORDER BY month), 2) AS abs_change,
            CASE
                WHEN LAG(total_expense) OVER (ORDER BY month) > 0
                THEN ROUND(
                    (total_expense - LAG(total_expense) OVER (ORDER BY month)) * 100.0
                    / LAG(total_expense) OVER (ORDER BY month),
                    2
                )
                ELSE NULL
            END AS mom_pct_change
        FROM monthly_exp
        ORDER BY month ASC
    """
    return db.fetch_df(sql, (int(user_id),), db_path=db_path)


def get_recurring_expenses(user_id: int, limit: int = 15, db_path: Optional[Path] = None) -> pd.DataFrame:
    """Identify likely recurring expenses seen in >=2 distinct months with stable amounts."""
    sql = """
        SELECT
            CASE WHEN trim(merchant) <> '' THEN merchant ELSE description END AS merchant_or_desc,
            category,
            payment_method,
            COUNT(DISTINCT strftime('%Y-%m', date)) AS months_seen,
            COUNT(*) AS occurrences,
            ROUND(AVG(amount), 2) AS avg_amount,
            ROUND(MIN(amount), 2) AS min_amount,
            ROUND(MAX(amount), 2) AS max_amount
        FROM transactions
        WHERE user_id = ? AND transaction_type = 'Expense'
        GROUP BY LOWER(CASE WHEN trim(merchant) <> '' THEN merchant ELSE description END), category
        HAVING COUNT(DISTINCT strftime('%Y-%m', date)) >= 2
           AND (MAX(amount) - MIN(amount)) <= (AVG(amount) * 0.25)
        ORDER BY months_seen DESC, avg_amount DESC
        LIMIT ?
    """
    return db.fetch_df(sql, (int(user_id), int(limit)), db_path=db_path)


def get_highest_value_transactions(
    user_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    limit: int = 10,
    db_path: Optional[Path] = None,
) -> pd.DataFrame:
    """Fetch top-N highest-value expenses."""
    where_sql, params = _build_filter_clause(user_id, start_date, end_date, ["Expense"])
    params.append(int(limit))
    sql = f"""
        SELECT
            transaction_id, date, description, merchant, category,
            payment_method, ROUND(amount, 2) AS amount
        FROM transactions
        WHERE {where_sql}
        ORDER BY amount DESC, date DESC
        LIMIT ?
    """
    return db.fetch_df(sql, tuple(params), db_path=db_path)


def get_payment_method_breakdown(
    user_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    categories: Optional[List[str]] = None,
    db_path: Optional[Path] = None,
) -> pd.DataFrame:
    """Payment method breakdown with percentage share via window function."""
    where_sql, params = _build_filter_clause(user_id, start_date, end_date, ["Expense"], categories)
    sql = f"""
        SELECT
            payment_method,
            COUNT(*) AS tx_count,
            ROUND(SUM(amount), 2) AS total_spent,
            ROUND(AVG(amount), 2) AS avg_amount,
            ROUND(SUM(amount) * 100.0 / SUM(SUM(amount)) OVER (), 2) AS share_pct
        FROM transactions
        WHERE {where_sql}
        GROUP BY payment_method
        ORDER BY total_spent DESC
    """
    return db.fetch_df(sql, tuple(params), db_path=db_path)


def get_daily_spending_series(
    user_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    categories: Optional[List[str]] = None,
    payment_methods: Optional[List[str]] = None,
    db_path: Optional[Path] = None,
) -> pd.DataFrame:
    """Daily total expense series for heatmaps and day-of-week charts."""
    where_sql, params = _build_filter_clause(
        user_id, start_date, end_date, ["Expense"], categories, payment_methods
    )
    sql = f"""
        SELECT date, ROUND(SUM(amount), 2) AS total_spent, COUNT(*) AS tx_count
        FROM transactions
        WHERE {where_sql}
        GROUP BY date
        ORDER BY date ASC
    """
    return db.fetch_df(sql, tuple(params), db_path=db_path)


def get_user_date_bounds(user_id: int, db_path: Optional[Path] = None) -> Optional[tuple[str, str]]:
    """Return (min_date, max_date) for a user's transactions."""
    df = db.fetch_df(
        "SELECT MIN(date) AS min_d, MAX(date) AS max_d FROM transactions WHERE user_id = ?",
        (int(user_id),),
        db_path=db_path,
    )
    if df.empty or pd.isna(df.iloc[0]["min_d"]):
        return None
    return str(df.iloc[0]["min_d"]), str(df.iloc[0]["max_d"])
