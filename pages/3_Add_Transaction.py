"""Page 3: Add Transaction — Single entry with real-time AI category prediction."""

from datetime import date

import streamlit as st

st.set_page_config(page_title="Add Transaction | FinTrack", page_icon="➕", layout="wide")

from database import db
from ml.categorization import predict_category
from utils.constants import EXPENSE_CATEGORIES, INCOME_CATEGORIES, PAYMENT_METHODS, TRANSACTION_TYPES
from utils.formatting import format_inr, format_pct
from utils.ui import render_page_header, require_auth
from utils.validators import validate_transaction_input

user = require_auth()
user_id = int(user["user_id"])

render_page_header(
    "Add Transaction",
    "Record income or expenses in INR (₹) with real-time NLP-powered expense categorization.",
)

left, right = st.columns([1.45, 1.0], gap="large")

with left:
    tx_type = st.radio("Transaction Type", TRANSACTION_TYPES, horizontal=True)
    col_d, col_a = st.columns(2)
    with col_d:
        tx_date = st.date_input("Transaction Date", value=date.today())
    with col_a:
        amount = st.number_input("Amount (₹)", min_value=1.0, max_value=100_000_000.0, value=500.0, step=50.0)

    description = st.text_input(
        "Description",
        placeholder="e.g., Swiggy food order, Uber ride payment, Electricity bill payment",
    )
    merchant = st.text_input("Merchant Name (Optional)", placeholder="e.g., Swiggy, Uber, Amazon, BESCOM")
    payment_method = st.selectbox("Payment Method", PAYMENT_METHODS, index=0)

    # Real-time AI prediction for expenses
    ai_pred = None
    suggested_cat = "Food and Dining" if tx_type == "Expense" else "Salary"
    if tx_type == "Expense" and (description.strip() or merchant.strip()):
        ai_pred = predict_category(description, merchant)
        if ai_pred["category"] in EXPENSE_CATEGORIES:
            suggested_cat = ai_pred["category"]

    categories_list = EXPENSE_CATEGORIES if tx_type == "Expense" else INCOME_CATEGORIES
    default_idx = categories_list.index(suggested_cat) if suggested_cat in categories_list else 0
    category = st.selectbox(
        "Category (auto-selected by AI — feel free to override)",
        categories_list,
        index=default_idx,
    )

    if st.button("💾 Save Transaction", type="primary", use_container_width=True):
        ok, errors, cleaned = validate_transaction_input(
            tx_date=tx_date,
            description=description,
            amount=amount,
            transaction_type=tx_type,
            category=category,
            payment_method=payment_method,
            merchant=merchant,
        )
        if not ok:
            for err in errors:
                st.error(err)
        else:
            tx_id = db.add_transaction(
                user_id=user_id,
                date=cleaned["date"],
                description=cleaned["description"],
                amount=cleaned["amount"],
                transaction_type=cleaned["transaction_type"],
                category=cleaned["category"],
                payment_method=cleaned["payment_method"],
                merchant=cleaned["merchant"],
            )
            st.success(
                f"Saved transaction #{tx_id}: {cleaned['transaction_type']} of "
                f"{format_inr(cleaned['amount'], 2)} under **{cleaned['category']}**."
            )

with right:
    st.subheader("🤖 Live AI Prediction Panel")
    if tx_type == "Income":
        st.info("AI auto-categorization applies to **Expense** descriptions. Select an income category like Salary, Freelance, Bonus, or Dividends.")
    elif ai_pred and ai_pred["model_available"]:
        st.markdown(
            f"""
            <div class="fs-kpi-card emerald" style="margin-bottom:0.9rem;">
                <div class="fs-kpi-label">Predicted Category</div>
                <div class="fs-kpi-value">{ai_pred['category']}</div>
                <div class="fs-kpi-sub">Confidence: {format_pct(ai_pred['confidence'] * 100)}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("**Top 3 Model Probabilities**")
        for cat_lbl, prob in ai_pred["top_3"]:
            st.markdown(f"<div style='display:flex; justify-content:space-between; font-size:0.86rem;'><span>{cat_lbl}</span><strong>{format_pct(prob*100)}</strong></div>", unsafe_allow_html=True)
            st.progress(min(max(prob, 0.0), 1.0))
        st.caption(f"Cleaned tokens: `{ai_pred['cleaned_text'] or '(empty)'}`")
    elif ai_pred and not ai_pred["model_available"]:
        st.warning("ML model file not found. Run `python -m ml.train_model` to enable AI suggestions.")
    else:
        st.info("Start typing a transaction description (e.g., *Amazon headphones purchase* or *Electricity bill payment*) to see live AI categorization.")

    st.markdown("---")
    st.markdown("**Try quick examples:**")
    st.caption("• `Swiggy food order` → Food and Dining")
    st.caption("• `Uber ride payment` → Transportation")
    st.caption("• `Amazon headphones purchase` → Shopping")
    st.caption("• `Electricity bill payment` → Bills and Utilities")
