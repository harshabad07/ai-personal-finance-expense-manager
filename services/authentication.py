"""Secure user authentication and demo account seeding for FinTrack.

Uses PBKDF2-HMAC-SHA256 with a cryptographically random 16-byte salt and
310,000 iterations (OWASP-recommended baseline) plus constant-time verification
via `hmac.compare_digest`. Requires zero paid APIs or external services.
"""

import hashlib
import hmac
import secrets
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

import pandas as pd

from database import db
from utils.constants import (
    DATASET_PATH,
    DEMO_USER_EMAIL,
    DEMO_USER_NAME,
    DEMO_USER_PASSWORD,
)
from utils.validators import validate_email, validate_name, validate_password

HASH_ALGO = "pbkdf2_sha256"
PBKDF2_ITERATIONS = 310_000
SALT_BYTES = 16


def hash_password(password: str) -> str:
    """Hash a plaintext password using PBKDF2-HMAC-SHA256 with a random salt."""
    salt = secrets.token_bytes(SALT_BYTES)
    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    return f"{HASH_ALGO}${PBKDF2_ITERATIONS}${salt.hex()}${derived.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a plaintext password against a stored PBKDF2 hash in constant time."""
    if not password or not stored_hash:
        return False
    try:
        algo, iter_str, salt_hex, hash_hex = stored_hash.split("$")
        if algo != HASH_ALGO:
            return False
        iterations = int(iter_str)
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(hash_hex)
    except (ValueError, TypeError):
        return False

    derived = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        iterations,
    )
    return hmac.compare_digest(derived, expected)


def register_user(
    name: str,
    email: str,
    password: str,
    confirm_password: str,
    db_path: Optional[Path] = None,
) -> Tuple[bool, Optional[Dict[str, Any]], str]:
    """Validate inputs, hash password securely, and create a new user."""
    ok_name, name_val = validate_name(name)
    if not ok_name:
        return False, None, name_val

    ok_email, email_val = validate_email(email)
    if not ok_email:
        return False, None, email_val

    ok_pw, pw_err = validate_password(password)
    if not ok_pw:
        return False, None, pw_err

    if password != confirm_password:
        return False, None, "Passwords do not match."

    pw_hash = hash_password(password)
    created, user_id, msg = db.create_user(name_val, email_val, pw_hash, db_path=db_path)
    if not created or user_id is None:
        return False, None, msg

    user = db.get_user_by_id(user_id, db_path=db_path)
    return True, user, "Registration successful! You can now explore your dashboard."


def authenticate_user(
    email: str,
    password: str,
    db_path: Optional[Path] = None,
) -> Tuple[bool, Optional[Dict[str, Any]], str]:
    """Verify credentials and return sanitized user dictionary (no password hash)."""
    ok_email, email_val = validate_email(email)
    if not ok_email:
        return False, None, "Please enter a valid email address."
    if not password:
        return False, None, "Please enter your password."

    user_row = db.get_user_by_email(email_val, db_path=db_path)
    if user_row is None or not verify_password(password, user_row["password_hash"]):
        return False, None, "Invalid email or password."

    safe_user = {
        "user_id": int(user_row["user_id"]),
        "name": user_row["name"],
        "email": user_row["email"],
        "created_at": user_row["created_at"],
    }
    return True, safe_user, "Signed in successfully."


def change_password(
    user_id: int,
    current_password: str,
    new_password: str,
    confirm_password: str,
    db_path: Optional[Path] = None,
) -> Tuple[bool, str]:
    """Allow an authenticated user to change their password safely."""
    user_info = db.get_user_by_id(user_id, db_path=db_path)
    if not user_info:
        return False, "User account not found."
    full_row = db.get_user_by_email(user_info["email"], db_path=db_path)
    if not full_row or not verify_password(current_password, full_row["password_hash"]):
        return False, "Current password is incorrect."
    ok_pw, pw_err = validate_password(new_password)
    if not ok_pw:
        return False, pw_err
    if new_password != confirm_password:
        return False, "New passwords do not match."
    db.update_user_password(user_id, hash_password(new_password), db_path=db_path)
    return True, "Password updated successfully."


def ensure_demo_user_seeded(db_path: Optional[Path] = None) -> int:
    """Create the synthetic demo account and seed realistic transactions + budgets once."""
    existing = db.get_user_by_email(DEMO_USER_EMAIL, db_path=db_path)
    if existing:
        return int(existing["user_id"])

    pw_hash = hash_password(DEMO_USER_PASSWORD)
    ok, user_id, _ = db.create_user(DEMO_USER_NAME, DEMO_USER_EMAIL, pw_hash, db_path=db_path)
    if not ok or user_id is None:
        refetched = db.get_user_by_email(DEMO_USER_EMAIL, db_path=db_path)
        return int(refetched["user_id"]) if refetched else 0

    # Seed user_id=1 from synthetic transactions.csv if available
    if DATASET_PATH.exists():
        df = pd.read_csv(DATASET_PATH)
        sample = df[df["user_id"] == 1].copy()
        if not sample.empty:
            rows = sample[
                ["date", "description", "amount", "transaction_type", "category", "payment_method", "merchant"]
            ].to_dict(orient="records")
            db.bulk_insert_transactions(user_id, rows, db_path=db_path)

            # Seed realistic monthly budgets for latest two months in the demo data
            dates = pd.to_datetime(sample["date"], errors="coerce").dropna()
            if not dates.empty:
                latest_period = dates.max().to_period("M")
                prev_period = latest_period - 1
                default_limits = {
                    "Overall": 68000,
                    "Rent": 18000,
                    "Food and Dining": 6500,
                    "Groceries": 8000,
                    "Transportation": 4500,
                    "Shopping": 9000,
                    "Bills and Utilities": 5000,
                    "Entertainment": 2500,
                    "Healthcare": 3000,
                    "Education": 3000,
                    "Travel": 6000,
                    "Investments": 10000,
                    "Other": 3000,
                }
                for period in (prev_period, latest_period):
                    for cat, limit in default_limits.items():
                        db.upsert_budget(
                            user_id=user_id,
                            category=cat,
                            monthly_limit=float(limit),
                            month=int(period.month),
                            year=int(period.year),
                            db_path=db_path,
                        )
    return user_id
