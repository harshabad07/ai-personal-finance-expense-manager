"""Comprehensive automated test suite for FinTrack.

Covers:
  - User authentication (registration, duplicate email, password hashing, login, change password)
  - Transaction CRUD (create, read, update, category override, delete)
  - CSV validation (valid file, missing columns, invalid rows, alias headers, empty CSV)
  - Expense categorization (NLP cleaning, tokenization, trained pipeline predictions)
  - Budget calculations (overall + category limits, 80% warning, >100% exceeded, copy previous month)
  - Savings & SQL analytics calculations (income, expenses, savings rate, CTE/window queries)
  - Anomaly detection (Isolation Forest flagging spikes, insufficient history handling)
  - Expense forecasting (time-based validation, insufficient history handling)
  - Strict user data isolation (User B cannot view/modify/delete User A's records)
  - Empty and invalid input handling + INR formatting
"""

from pathlib import Path
import numpy as np
import pandas as pd
import pytest

from database import db
from ml.anomaly_detection import MIN_EXPENSES_REQUIRED, detect_unusual_spending
from ml.categorization import clean_text, predict_category, tokenize_text
from ml.forecasting import MIN_MONTHS_REQUIRED, forecast_monthly_expenses
from services import analytics, budget, insights
from services.authentication import (
    authenticate_user,
    change_password,
    hash_password,
    register_user,
    verify_password,
)
from utils.formatting import format_inr, format_pct
from utils.validators import (
    validate_budget_input,
    validate_csv_dataframe,
    validate_transaction_input,
)


@pytest.fixture()
def temp_db(tmp_path: Path) -> Path:
    db_file = tmp_path / "test_fintrack.db"
    db.init_db(db_file)
    return db_file


# ---------- 1. Authentication ----------

def test_password_hashing_salted_and_verified():
    h1 = hash_password("SecurePass123")
    h2 = hash_password("SecurePass123")
    assert h1 != h2  # Random salt per hash
    assert verify_password("SecurePass123", h1) is True
    assert verify_password("WrongPass123", h1) is False
    assert verify_password("", h1) is False


def test_register_and_login_flow(temp_db: Path):
    ok, user, msg = register_user("Priya Nair", "priya@example.com", "FinTrack2026", "FinTrack2026", db_path=temp_db)
    assert ok is True
    assert user is not None
    assert user["email"] == "priya@example.com"

    # Duplicate email blocked
    ok_dup, _, dup_msg = register_user("Priya Two", "PRIYA@example.com", "FinTrack2026", "FinTrack2026", db_path=temp_db)
    assert ok_dup is False
    assert "already exists" in dup_msg.lower()

    # Valid login
    ok_login, logged_user, _ = authenticate_user("priya@example.com", "FinTrack2026", db_path=temp_db)
    assert ok_login is True
    assert logged_user["user_id"] == user["user_id"]
    assert "password_hash" not in logged_user

    # Wrong password rejected
    ok_bad, _, _ = authenticate_user("priya@example.com", "Incorrect999", db_path=temp_db)
    assert ok_bad is False

    # Change password
    ok_chg, _ = change_password(user["user_id"], "FinTrack2026", "NewPass2027", "NewPass2027", db_path=temp_db)
    assert ok_chg is True
    assert authenticate_user("priya@example.com", "FinTrack2026", db_path=temp_db)[0] is False
    assert authenticate_user("priya@example.com", "NewPass2027", db_path=temp_db)[0] is True


def test_register_invalid_inputs(temp_db: Path):
    assert register_user("A", "a@b.com", "Pass1234", "Pass1234", db_path=temp_db)[0] is False
    assert register_user("Valid Name", "bad-email", "Pass1234", "Pass1234", db_path=temp_db)[0] is False
    assert register_user("Valid Name", "ok@example.com", "short1", "short1", db_path=temp_db)[0] is False
    assert register_user("Valid Name", "ok@example.com", "NoNumbersHere", "NoNumbersHere", db_path=temp_db)[0] is False
    assert register_user("Valid Name", "ok@example.com", "Pass1234", "Mismatch1", db_path=temp_db)[0] is False


# ---------- 2. Transaction CRUD & User Isolation ----------

def test_transaction_crud_and_user_isolation(temp_db: Path):
    _, u1, _ = register_user("Alice Kumar", "alice@example.com", "AlicePass1", "AlicePass1", db_path=temp_db)
    _, u2, _ = register_user("Rohan Verma", "rohan@example.com", "RohanPass1", "RohanPass1", db_path=temp_db)
    id1, id2 = u1["user_id"], u2["user_id"]

    tx_a = db.add_transaction(id1, "2026-11-10", "Swiggy lunch", 450.0, "Expense", "Food and Dining", "UPI", "Swiggy", db_path=temp_db)
    tx_b = db.add_transaction(id2, "2026-11-11", "Uber airport", 780.0, "Expense", "Transportation", "Credit Card", "Uber", db_path=temp_db)

    # Isolation checks
    df1 = db.get_transactions_df(id1, db_path=temp_db)
    df2 = db.get_transactions_df(id2, db_path=temp_db)
    assert len(df1) == 1 and int(df1.iloc[0]["transaction_id"]) == tx_a
    assert len(df2) == 1 and int(df2.iloc[0]["transaction_id"]) == tx_b
    assert db.get_transaction_by_id(id2, tx_a, db_path=temp_db) is None
    assert db.update_transaction(id2, tx_a, "2026-11-10", "Hacked", 99.0, "Expense", "Other", "UPI", db_path=temp_db) is False
    assert db.delete_transaction(id2, tx_a, db_path=temp_db) is False

    # Owner can update & override category & delete
    assert db.update_transaction_category(id1, tx_a, "Groceries", db_path=temp_db) is True
    assert db.get_transaction_by_id(id1, tx_a, db_path=temp_db)["category"] == "Groceries"
    assert db.delete_transaction(id1, tx_a, db_path=temp_db) is True
    assert db.count_user_transactions(id1, db_path=temp_db) == 0
    assert db.count_user_transactions(id2, db_path=temp_db) == 1


# ---------- 3. Validation & CSV Import ----------

def test_transaction_and_csv_validation():
    ok, errs, cleaned = validate_transaction_input("2026-12-01", "Swiggy biryani", "₹499.50", "expense", "Food and Dining", "upi", "Swiggy")
    assert ok is True and not errs
    assert cleaned["amount"] == 499.50
    assert cleaned["transaction_type"] == "Expense"
    assert cleaned["payment_method"] == "UPI"

    # Negative amount / invalid date / empty description rejected
    ok_bad, bad_errs, _ = validate_transaction_input("not-a-date", "", -50, "Unknown", "FakeCat", "Bitcoin")
    assert ok_bad is False and len(bad_errs) >= 4

    # Empty CSV
    assert validate_csv_dataframe(pd.DataFrame())[0] is False

    # Missing required columns
    bad_cols = pd.DataFrame([{"date": "2026-12-01", "amount": 100}])
    ok_mc, _, mc_errs = validate_csv_dataframe(bad_cols)
    assert ok_mc is False and "Missing required" in mc_errs[0]

    # Mixed valid + invalid CSV with blank category for AI prediction
    mixed = pd.DataFrame([
        {"date": "2026-12-01", "description": "Swiggy dinner", "amount": 350, "transaction_type": "Expense", "category": "", "payment_method": "UPI", "merchant": "Swiggy"},
        {"date": "2026-12-02", "description": "Invalid neg", "amount": -20, "transaction_type": "Expense", "category": "Other", "payment_method": "Cash", "merchant": ""},
    ])
    ok_mix, valid_df, mix_errs = validate_csv_dataframe(mixed)
    assert ok_mix is True
    assert len(valid_df) == 1
    assert bool(valid_df.iloc[0]["needs_ai_category"]) is True
    assert len(mix_errs) == 1


# ---------- 4. Expense Categorization ----------

def test_nlp_cleaning_and_predictions():
    assert clean_text("Swiggy Food Order #12345 via UPI Rs. 450!") == "swiggy food order"
    assert tokenize_text("Amazon Headphones Purchase!!") == ["amazon", "headphones", "purchase"]

    cases = [
        ("Swiggy food order", "Swiggy", "Food and Dining"),
        ("Uber ride payment", "Uber", "Transportation"),
        ("Amazon headphones purchase", "Amazon", "Shopping"),
        ("Electricity bill payment", "BESCOM", "Bills and Utilities"),
    ]
    for desc, merch, expected in cases:
        res = predict_category(desc, merch)
        assert res["model_available"] is True
        assert res["category"] == expected
        assert 0.0 <= res["confidence"] <= 1.0
        assert len(res["top_3"]) == 3


# ---------- 5. Budget & Savings Analytics ----------

def test_budget_utilization_and_alerts(temp_db: Path):
    _, u, _ = register_user("Budget Tester", "budget@example.com", "Budget1234", "Budget1234", db_path=temp_db)
    uid = u["user_id"]

    # Expenses in Nov 2026
    db.add_transaction(uid, "2026-11-01", "Monthly salary", 100000.0, "Income", "Salary", "Bank Transfer", "Employer", db_path=temp_db)
    db.add_transaction(uid, "2026-11-05", "Food orders", 4200.0, "Expense", "Food and Dining", "UPI", "Swiggy", db_path=temp_db)   # 84% of 5000 -> Warning
    db.add_transaction(uid, "2026-11-08", "Shopping mall", 6500.0, "Expense", "Shopping", "Credit Card", "Amazon", db_path=temp_db)  # 130% of 5000 -> Exceeded
    db.add_transaction(uid, "2026-11-10", "Metro card", 500.0, "Expense", "Transportation", "UPI", "Metro", db_path=temp_db)         # 25% of 2000 -> On Track

    assert budget.save_budget(uid, "Overall", 20000.0, 11, 2026, db_path=temp_db)[0] is True
    assert budget.save_budget(uid, "Food and Dining", 5000.0, 11, 2026, db_path=temp_db)[0] is True
    assert budget.save_budget(uid, "Shopping", 5000.0, 11, 2026, db_path=temp_db)[0] is True
    assert budget.save_budget(uid, "Transportation", 2000.0, 11, 2026, db_path=temp_db)[0] is True
    assert validate_budget_input("Shopping", -100, 13, 1990)[0] is False

    util = budget.get_budget_utilization(uid, 11, 2026, db_path=temp_db).set_index("category")
    assert util.loc["Overall", "actual_spent"] == 11200.0
    assert util.loc["Overall", "remaining"] == 8800.0
    assert util.loc["Overall", "status"] == "On Track"
    assert util.loc["Food and Dining", "status"] == "Warning"
    assert util.loc["Shopping", "status"] == "Exceeded"
    assert util.loc["Transportation", "status"] == "On Track"

    alerts = budget.get_budget_alerts(uid, 11, 2026, db_path=temp_db)
    assert len(alerts) == 2

    # Copy to Dec 2026
    assert budget.copy_budgets_from_previous_month(uid, 12, 2026, db_path=temp_db) == 4

    # Savings calculations
    summary = analytics.get_financial_summary(uid, db_path=temp_db)
    assert summary["total_income"] == 100000.0
    assert summary["total_expenses"] == 11200.0
    assert summary["net_savings"] == 88800.0
    assert summary["savings_rate"] == 88.8

    # Dynamic insights reflect real data
    ins = insights.generate_insights(uid, 11, 2026, db_path=temp_db)
    assert any("Shopping" in i["title"] and "Exceeded" in i["title"] for i in ins)


# ---------- 6. Anomaly Detection & Forecasting ----------

def test_anomaly_detection_insufficient_and_spike():
    # Empty & insufficient history handled gracefully
    assert detect_unusual_spending(pd.DataFrame())["status"] == "insufficient_data"
    small_df = pd.DataFrame([
        {"date": f"2026-10-{i+1:02d}", "description": "Coffee", "amount": 200.0, "transaction_type": "Expense", "category": "Food and Dining", "payment_method": "UPI"}
        for i in range(MIN_EXPENSES_REQUIRED - 5)
    ])
    assert detect_unusual_spending(small_df)["status"] == "insufficient_data"

    # Realistic history with 1 obvious spike
    rows = []
    for i in range(40):
        rows.append({
            "date": (pd.Timestamp("2026-08-01") + pd.Timedelta(days=i)).strftime("%Y-%m-%d"),
            "description": "Swiggy lunch",
            "amount": float(280 + (i % 5) * 40),
            "transaction_type": "Expense",
            "category": "Food and Dining",
            "payment_method": "UPI",
        })
    rows.append({
        "date": "2026-09-12",
        "description": "Luxury corporate banquet",
        "amount": 35000.0,
        "transaction_type": "Expense",
        "category": "Food and Dining",
        "payment_method": "Credit Card",
    })
    res = detect_unusual_spending(pd.DataFrame(rows), contamination=0.05)
    assert res["status"] == "ok"
    assert res["flagged_count"] >= 1
    assert 35000.0 in res["flagged_df"]["amount"].values
    assert len(res["flagged_df"].iloc[0]["explanation"]) > 15


def test_forecasting_insufficient_and_valid():
    short_df = pd.DataFrame([
        {"date": f"2026-{m:02d}-10", "amount": 30000.0, "transaction_type": "Expense"}
        for m in range(1, MIN_MONTHS_REQUIRED - 1)
    ])
    assert forecast_monthly_expenses(short_df)["status"] == "insufficient_data"

    # 12 months history
    rng = np.random.default_rng(7)
    hist_df = pd.DataFrame([
        {"date": (pd.Timestamp("2025-11-15") + pd.DateOffset(months=i)).strftime("%Y-%m-%d"),
         "amount": float(40000 + i * 800 + rng.normal(0, 1200)),
         "transaction_type": "Expense"}
        for i in range(12)
    ])
    res = forecast_monthly_expenses(hist_df, horizon=3, exclude_incomplete_current=False)
    assert res["status"] == "ok"
    assert len(res["forecast_df"]) == 3
    assert len(res["comparison_df"]) == 4
    assert res["best_rmse"] >= 0


# ---------- 7. Formatting ----------

def test_inr_formatting():
    assert format_inr(0) == "₹0"
    assert format_inr(950) == "₹950"
    assert format_inr(123456) == "₹1,23,456"
    assert format_inr(12345678.5, decimals=2) == "₹1,23,45,678.50"
    assert format_inr(-4500) == "-₹4,500"
    assert format_pct(24.567) == "24.6%"
