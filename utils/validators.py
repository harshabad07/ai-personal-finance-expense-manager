"""Input validation helpers for FinTrack."""

import re
from datetime import date, datetime
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from utils.constants import (
    ALL_CATEGORIES,
    BUDGET_OVERALL_KEY,
    EXPENSE_CATEGORIES,
    PAYMENT_METHODS,
    TRANSACTION_TYPES,
)

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def validate_name(name: str) -> Tuple[bool, str]:
    cleaned = (name or "").strip()
    if len(cleaned) < 2:
        return False, "Full name must be at least 2 characters."
    if len(cleaned) > 80:
        return False, "Full name must be 80 characters or fewer."
    return True, cleaned


def validate_email(email: str) -> Tuple[bool, str]:
    cleaned = (email or "").strip().lower()
    if not cleaned or not EMAIL_REGEX.match(cleaned):
        return False, "Please enter a valid email address."
    if len(cleaned) > 120:
        return False, "Email address is too long."
    return True, cleaned


def validate_password(password: str) -> Tuple[bool, str]:
    if not password or len(password) < 8:
        return False, "Password must be at least 8 characters long."
    if len(password) > 128:
        return False, "Password is too long."
    if not re.search(r"[A-Za-z]", password):
        return False, "Password must contain at least one letter."
    if not re.search(r"\d", password):
        return False, "Password must contain at least one number."
    return True, ""


def validate_transaction_input(
    tx_date: Any,
    description: str,
    amount: Any,
    transaction_type: str,
    category: str,
    payment_method: str,
    merchant: str = "",
) -> Tuple[bool, List[str], Dict[str, Any]]:
    """Validate a single transaction entry and return (is_valid, errors, cleaned_data)."""
    errors: List[str] = []

    # Date validation
    parsed_date: Optional[str] = None
    if isinstance(tx_date, (date, datetime)):
        parsed_date = tx_date.strftime("%Y-%m-%d")
    elif isinstance(tx_date, str):
        raw_d = tx_date.strip()
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d"):
            try:
                parsed_date = datetime.strptime(raw_d, fmt).strftime("%Y-%m-%d")
                break
            except ValueError:
                continue
    if not parsed_date:
        errors.append("Date must be a valid date (YYYY-MM-DD).")

    # Description validation
    clean_desc = (description or "").strip()
    if len(clean_desc) < 2:
        errors.append("Description must be at least 2 characters.")
    elif len(clean_desc) > 250:
        errors.append("Description must be 250 characters or fewer.")

    # Amount validation
    clean_amount: Optional[float] = None
    try:
        val = float(str(amount).replace(",", "").replace("₹", "").strip())
        if val != val or val <= 0:
            errors.append("Amount must be a positive number greater than 0.")
        elif val > 100_000_000:
            errors.append("Amount exceeds the supported limit (₹10,00,00,000).")
        else:
            clean_amount = round(val, 2)
    except (TypeError, ValueError):
        errors.append("Amount must be a valid numeric value.")

    # Type validation
    clean_type = (transaction_type or "").strip().title()
    if clean_type not in TRANSACTION_TYPES:
        errors.append(f"Transaction type must be one of: {', '.join(TRANSACTION_TYPES)}.")

    # Category validation
    clean_cat = (category or "").strip()
    if not clean_cat:
        errors.append("Category is required.")
    elif clean_cat not in ALL_CATEGORIES:
        errors.append(f"Unknown category: '{clean_cat}'.")

    # Payment method validation
    clean_pm = (payment_method or "").strip()
    pm_lookup = {pm.lower(): pm for pm in PAYMENT_METHODS}
    if clean_pm.lower() in pm_lookup:
        clean_pm = pm_lookup[clean_pm.lower()]
    else:
        errors.append(f"Payment method must be one of: {', '.join(PAYMENT_METHODS)}.")

    # Merchant validation
    clean_merchant = (merchant or "").strip()[:100]

    cleaned = {
        "date": parsed_date,
        "description": clean_desc,
        "amount": clean_amount,
        "transaction_type": clean_type,
        "category": clean_cat,
        "payment_method": clean_pm,
        "merchant": clean_merchant,
    }
    return len(errors) == 0, errors, cleaned


def validate_budget_input(
    category: str,
    monthly_limit: Any,
    month: Any,
    year: Any,
) -> Tuple[bool, List[str], Dict[str, Any]]:
    """Validate budget input fields."""
    errors: List[str] = []

    clean_cat = (category or "").strip()
    valid_budget_cats = [BUDGET_OVERALL_KEY] + EXPENSE_CATEGORIES
    if clean_cat not in valid_budget_cats:
        errors.append(f"Budget category must be '{BUDGET_OVERALL_KEY}' or a valid expense category.")

    clean_limit = None
    try:
        val = float(monthly_limit)
        if val != val or val <= 0:
            errors.append("Monthly budget limit must be greater than 0.")
        elif val > 100_000_000:
            errors.append("Monthly budget limit is too large.")
        else:
            clean_limit = round(val, 2)
    except (TypeError, ValueError):
        errors.append("Monthly budget limit must be a valid number.")

    clean_month = None
    try:
        m = int(month)
        if 1 <= m <= 12:
            clean_month = m
        else:
            errors.append("Month must be between 1 and 12.")
    except (TypeError, ValueError):
        errors.append("Month must be an integer between 1 and 12.")

    clean_year = None
    try:
        y = int(year)
        if 2000 <= y <= 2100:
            clean_year = y
        else:
            errors.append("Year must be between 2000 and 2100.")
    except (TypeError, ValueError):
        errors.append("Year must be a valid four-digit year.")

    return (
        len(errors) == 0,
        errors,
        {
            "category": clean_cat,
            "monthly_limit": clean_limit,
            "month": clean_month,
            "year": clean_year,
        },
    )


REQUIRED_CSV_COLUMNS = {"date", "description", "amount", "transaction_type", "payment_method"}
OPTIONAL_CSV_COLUMNS = {"category", "merchant"}


def validate_csv_dataframe(df: pd.DataFrame) -> Tuple[bool, pd.DataFrame, List[str]]:
    """Validate an uploaded CSV DataFrame for bulk transaction import.

    Returns (success, valid_rows_df, error_messages).
    """
    if df is None or df.empty:
        return False, pd.DataFrame(), ["The uploaded CSV file is empty."]

    # Normalize column names
    normalized_cols = {col: col.strip().lower().replace(" ", "_") for col in df.columns}
    work_df = df.rename(columns=normalized_cols).copy()

    # Support friendly aliases
    aliases = {
        "type": "transaction_type",
        "payment": "payment_method",
        "mode": "payment_method",
        "desc": "description",
        "narration": "description",
    }
    for alias, target in aliases.items():
        if alias in work_df.columns and target not in work_df.columns:
            work_df = work_df.rename(columns={alias: target})

    missing = REQUIRED_CSV_COLUMNS - set(work_df.columns)
    if missing:
        return (
            False,
            pd.DataFrame(),
            [f"Missing required CSV column(s): {', '.join(sorted(missing))}"],
        )

    valid_rows: List[Dict[str, Any]] = []
    errors: List[str] = []

    for idx, row in work_df.iterrows():
        row_num = int(idx) + 2  # Account for 1-based header row
        tx_type = str(row.get("transaction_type", "")).strip().title()
        raw_cat = ""
        if "category" in work_df.columns and pd.notna(row.get("category")):
            raw_cat = str(row.get("category")).strip()

        # Default category placeholder if omitted; ML categorization fills Expense rows later
        cat_to_validate = raw_cat if raw_cat else ("Other Income" if tx_type == "Income" else "Other")
        merchant = ""
        if "merchant" in work_df.columns and pd.notna(row.get("merchant")):
            merchant = str(row.get("merchant")).strip()

        is_ok, row_errs, cleaned = validate_transaction_input(
            tx_date=row.get("date"),
            description=str(row.get("description", "")) if pd.notna(row.get("description")) else "",
            amount=row.get("amount"),
            transaction_type=tx_type,
            category=cat_to_validate,
            payment_method=str(row.get("payment_method", "")) if pd.notna(row.get("payment_method")) else "",
            merchant=merchant,
        )
        if not is_ok:
            # Allow missing category to stay blank for ML prediction flagging
            errors.append(f"Row {row_num}: {'; '.join(row_errs)}")
        else:
            cleaned["needs_ai_category"] = (not raw_cat) and (tx_type == "Expense")
            valid_rows.append(cleaned)

    if not valid_rows:
        return False, pd.DataFrame(), errors or ["No valid rows found in CSV."]

    return True, pd.DataFrame(valid_rows), errors
