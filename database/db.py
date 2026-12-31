"""SQLite database connection, initialization, and CRUD helpers for FinTrack.

All queries use parameterized placeholders to prevent SQL injection and strictly
filter by `user_id` to guarantee tenant/user-level data isolation.
"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Dict, Iterator, List, Optional, Tuple

import pandas as pd

from utils.constants import DB_PATH, SCHEMA_PATH


def get_db_path(db_path: Optional[Path] = None) -> Path:
    return Path(db_path) if db_path is not None else DB_PATH


@contextmanager
def get_connection(db_path: Optional[Path] = None) -> Iterator[sqlite3.Connection]:
    """Yield a SQLite connection with foreign keys enabled and dict-like row access."""
    target = get_db_path(db_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: Optional[Path] = None) -> None:
    """Create tables and indexes from schema.sql if they do not exist."""
    schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
    with get_connection(db_path) as conn:
        conn.executescript(schema_sql)


# ---------- User Operations ----------

def create_user(
    name: str,
    email: str,
    password_hash: str,
    db_path: Optional[Path] = None,
) -> Tuple[bool, Optional[int], str]:
    try:
        with get_connection(db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO users (name, email, password_hash)
                VALUES (?, ?, ?)
                """,
                (name.strip(), email.strip().lower(), password_hash),
            )
            return True, int(cursor.lastrowid), "Account created successfully."
    except sqlite3.IntegrityError:
        return False, None, "An account with this email already exists."


def get_user_by_email(email: str, db_path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT user_id, name, email, password_hash, created_at FROM users WHERE email = ?",
            (email.strip().lower(),),
        ).fetchone()
    return dict(row) if row else None


def get_user_by_id(user_id: int, db_path: Optional[Path] = None) -> Optional[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT user_id, name, email, created_at FROM users WHERE user_id = ?",
            (int(user_id),),
        ).fetchone()
    return dict(row) if row else None


def update_user_profile(user_id: int, name: str, db_path: Optional[Path] = None) -> bool:
    with get_connection(db_path) as conn:
        cur = conn.execute(
            "UPDATE users SET name = ? WHERE user_id = ?",
            (name.strip(), int(user_id)),
        )
        return cur.rowcount > 0


def update_user_password(user_id: int, password_hash: str, db_path: Optional[Path] = None) -> bool:
    with get_connection(db_path) as conn:
        cur = conn.execute(
            "UPDATE users SET password_hash = ? WHERE user_id = ?",
            (password_hash, int(user_id)),
        )
        return cur.rowcount > 0


# ---------- Transaction Operations ----------

def add_transaction(
    user_id: int,
    date: str,
    description: str,
    amount: float,
    transaction_type: str,
    category: str,
    payment_method: str,
    merchant: str = "",
    is_anomaly_flagged: int = 0,
    db_path: Optional[Path] = None,
) -> int:
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            INSERT INTO transactions
                (user_id, date, description, amount, transaction_type, category,
                 payment_method, merchant, is_anomaly_flagged)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(user_id),
                date,
                description.strip(),
                round(float(amount), 2),
                transaction_type,
                category.strip(),
                payment_method,
                merchant.strip(),
                int(bool(is_anomaly_flagged)),
            ),
        )
        return int(cursor.lastrowid)


def bulk_insert_transactions(
    user_id: int,
    rows: List[Dict[str, Any]],
    db_path: Optional[Path] = None,
) -> int:
    if not rows:
        return 0
    payload = [
        (
            int(user_id),
            r["date"],
            str(r["description"]).strip(),
            round(float(r["amount"]), 2),
            r["transaction_type"],
            str(r["category"]).strip(),
            r["payment_method"],
            str(r.get("merchant", "")).strip(),
            int(bool(r.get("is_anomaly_flagged", 0))),
        )
        for r in rows
    ]
    with get_connection(db_path) as conn:
        conn.executemany(
            """
            INSERT INTO transactions
                (user_id, date, description, amount, transaction_type, category,
                 payment_method, merchant, is_anomaly_flagged)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            payload,
        )
    return len(payload)


def get_transactions_df(
    user_id: int,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    transaction_types: Optional[List[str]] = None,
    categories: Optional[List[str]] = None,
    payment_methods: Optional[List[str]] = None,
    search_text: Optional[str] = None,
    db_path: Optional[Path] = None,
) -> pd.DataFrame:
    """Fetch user-isolated transactions with optional dynamic filters."""
    clauses = ["user_id = ?"]
    params: List[Any] = [int(user_id)]

    if start_date:
        clauses.append("date >= ?")
        params.append(start_date)
    if end_date:
        clauses.append("date <= ?")
        params.append(end_date)
    if transaction_types:
        placeholders = ",".join("?" for _ in transaction_types)
        clauses.append(f"transaction_type IN ({placeholders})")
        params.extend(transaction_types)
    if categories:
        placeholders = ",".join("?" for _ in categories)
        clauses.append(f"category IN ({placeholders})")
        params.extend(categories)
    if payment_methods:
        placeholders = ",".join("?" for _ in payment_methods)
        clauses.append(f"payment_method IN ({placeholders})")
        params.extend(payment_methods)
    if search_text and search_text.strip():
        like = f"%{search_text.strip().lower()}%"
        clauses.append("(LOWER(description) LIKE ? OR LOWER(merchant) LIKE ? OR LOWER(category) LIKE ?)")
        params.extend([like, like, like])

    sql = f"""
        SELECT
            transaction_id, user_id, date, description, amount,
            transaction_type, category, payment_method, merchant,
            is_anomaly_flagged, created_at, updated_at
        FROM transactions
        WHERE {' AND '.join(clauses)}
        ORDER BY date DESC, transaction_id DESC
    """
    with get_connection(db_path) as conn:
        df = pd.read_sql_query(sql, conn, params=params)
    return df


def get_transaction_by_id(
    user_id: int,
    transaction_id: int,
    db_path: Optional[Path] = None,
) -> Optional[Dict[str, Any]]:
    with get_connection(db_path) as conn:
        row = conn.execute(
            """
            SELECT transaction_id, user_id, date, description, amount,
                   transaction_type, category, payment_method, merchant, is_anomaly_flagged
            FROM transactions
            WHERE user_id = ? AND transaction_id = ?
            """,
            (int(user_id), int(transaction_id)),
        ).fetchone()
    return dict(row) if row else None


def update_transaction(
    user_id: int,
    transaction_id: int,
    date: str,
    description: str,
    amount: float,
    transaction_type: str,
    category: str,
    payment_method: str,
    merchant: str = "",
    db_path: Optional[Path] = None,
) -> bool:
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            UPDATE transactions
            SET date = ?, description = ?, amount = ?, transaction_type = ?,
                category = ?, payment_method = ?, merchant = ?, updated_at = datetime('now')
            WHERE user_id = ? AND transaction_id = ?
            """,
            (
                date,
                description.strip(),
                round(float(amount), 2),
                transaction_type,
                category.strip(),
                payment_method,
                merchant.strip(),
                int(user_id),
                int(transaction_id),
            ),
        )
        return cur.rowcount > 0


def update_transaction_category(
    user_id: int,
    transaction_id: int,
    category: str,
    db_path: Optional[Path] = None,
) -> bool:
    with get_connection(db_path) as conn:
        cur = conn.execute(
            """
            UPDATE transactions
            SET category = ?, updated_at = datetime('now')
            WHERE user_id = ? AND transaction_id = ?
            """,
            (category.strip(), int(user_id), int(transaction_id)),
        )
        return cur.rowcount > 0


def delete_transaction(
    user_id: int,
    transaction_id: int,
    db_path: Optional[Path] = None,
) -> bool:
    with get_connection(db_path) as conn:
        cur = conn.execute(
            "DELETE FROM transactions WHERE user_id = ? AND transaction_id = ?",
            (int(user_id), int(transaction_id)),
        )
        return cur.rowcount > 0


def delete_all_user_transactions(user_id: int, db_path: Optional[Path] = None) -> int:
    with get_connection(db_path) as conn:
        cur = conn.execute("DELETE FROM transactions WHERE user_id = ?", (int(user_id),))
        return cur.rowcount


def count_user_transactions(user_id: int, db_path: Optional[Path] = None) -> int:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT COUNT(*) AS cnt FROM transactions WHERE user_id = ?",
            (int(user_id),),
        ).fetchone()
    return int(row["cnt"]) if row else 0


# ---------- Budget Operations ----------

def upsert_budget(
    user_id: int,
    category: str,
    monthly_limit: float,
    month: int,
    year: int,
    db_path: Optional[Path] = None,
) -> int:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO budgets (user_id, category, monthly_limit, month, year)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id, category, month, year)
            DO UPDATE SET monthly_limit = excluded.monthly_limit,
                          updated_at = datetime('now')
            """,
            (int(user_id), category.strip(), round(float(monthly_limit), 2), int(month), int(year)),
        )
        row = conn.execute(
            """
            SELECT budget_id FROM budgets
            WHERE user_id = ? AND category = ? AND month = ? AND year = ?
            """,
            (int(user_id), category.strip(), int(month), int(year)),
        ).fetchone()
        return int(row["budget_id"]) if row else 0


def get_budgets_df(
    user_id: int,
    month: Optional[int] = None,
    year: Optional[int] = None,
    db_path: Optional[Path] = None,
) -> pd.DataFrame:
    clauses = ["user_id = ?"]
    params: List[Any] = [int(user_id)]
    if month is not None:
        clauses.append("month = ?")
        params.append(int(month))
    if year is not None:
        clauses.append("year = ?")
        params.append(int(year))

    sql = f"""
        SELECT budget_id, user_id, category, monthly_limit, month, year, updated_at
        FROM budgets
        WHERE {' AND '.join(clauses)}
        ORDER BY CASE WHEN category = 'Overall' THEN 0 ELSE 1 END, category ASC
    """
    with get_connection(db_path) as conn:
        return pd.read_sql_query(sql, conn, params=params)


def delete_budget(user_id: int, budget_id: int, db_path: Optional[Path] = None) -> bool:
    with get_connection(db_path) as conn:
        cur = conn.execute(
            "DELETE FROM budgets WHERE user_id = ? AND budget_id = ?",
            (int(user_id), int(budget_id)),
        )
        return cur.rowcount > 0


def fetch_df(query: str, params: Tuple[Any, ...] = (), db_path: Optional[Path] = None) -> pd.DataFrame:
    """Execute a read-only parameterized SQL query and return a DataFrame."""
    with get_connection(db_path) as conn:
        return pd.read_sql_query(query, conn, params=params)
