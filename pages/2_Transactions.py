"""Page 2: Transactions — Search, Filter, Edit, Delete, CSV Import & CSV Export."""

from datetime import date

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Transactions | FinTrack", page_icon="💳", layout="wide")

from database import db
from ml.categorization import predict_categories_batch
from utils.constants import (
    ALL_CATEGORIES,
    EXPENSE_CATEGORIES,
    INCOME_CATEGORIES,
    PAYMENT_METHODS,
    TRANSACTION_TYPES,
)
from utils.formatting import format_date_display, format_inr
from utils.ui import render_empty_state, render_page_header, require_auth
from utils.validators import validate_csv_dataframe, validate_transaction_input

user = require_auth()
user_id = int(user["user_id"])

render_page_header(
    "Transactions",
    "Search, filter, edit, delete, bulk import from CSV with AI auto-categorization, and export your history.",
)

tab_list, tab_import = st.tabs(["📋 Manage Transactions", "📤 Bulk Import CSV"])

with tab_list:
    # Search & Filter Controls
    c1, c2, c3, c4 = st.columns([1.6, 1.0, 1.1, 1.1])
    with c1:
        search_q = st.text_input("Search description, merchant or category", placeholder="e.g., Swiggy, rent, Uber")
    with c2:
        f_types = st.multiselect("Type", TRANSACTION_TYPES, default=[])
    with c3:
        f_cats = st.multiselect("Category", ALL_CATEGORIES, default=[])
    with c4:
        f_pms = st.multiselect("Payment Mode", PAYMENT_METHODS, default=[])

    df = db.get_transactions_df(
        user_id=user_id,
        transaction_types=f_types or None,
        categories=f_cats or None,
        payment_methods=f_pms or None,
        search_text=search_q,
    )

    if df.empty:
        render_empty_state(
            "No transactions found",
            "Add a new transaction or upload a CSV file, or adjust your search filters.",
        )
    else:
        exp_sum = float(df[df["transaction_type"] == "Expense"]["amount"].sum())
        inc_sum = float(df[df["transaction_type"] == "Income"]["amount"].sum())
        m1, m2, m3, m4 = st.columns([1, 1, 1, 1.2])
        m1.metric("Records Shown", f"{len(df):,}")
        m2.metric("Filtered Income", format_inr(inc_sum))
        m3.metric("Filtered Expenses", format_inr(exp_sum))
        with m4:
            export_cols = ["transaction_id", "date", "description", "merchant", "transaction_type", "category", "payment_method", "amount"]
            csv_bytes = df[export_cols].to_csv(index=False).encode("utf-8")
            st.download_button(
                "⬇️ Export Filtered CSV",
                data=csv_bytes,
                file_name=f"fintrack_transactions_{date.today().isoformat()}.csv",
                mime="text/csv",
                use_container_width=True,
            )

        display_df = df.copy()
        display_df["Date"] = display_df["date"].apply(format_date_display)
        display_df["Amount (₹)"] = display_df["amount"].apply(lambda v: format_inr(v, decimals=2))
        st.dataframe(
            display_df[["transaction_id", "Date", "description", "merchant", "transaction_type", "category", "payment_method", "Amount (₹)"]].rename(
                columns={
                    "transaction_id": "ID",
                    "description": "Description",
                    "merchant": "Merchant",
                    "transaction_type": "Type",
                    "category": "Category",
                    "payment_method": "Payment Mode",
                }
            ),
            use_container_width=True,
            hide_index=True,
            height=380,
        )

        # Edit / Delete section
        st.markdown("---")
        st.subheader("Edit or Delete a Transaction")
        tx_options = {
            f"#{int(r.transaction_id)} | {r.date} | {r.description[:38]} | {format_inr(r.amount)} ({r.category})": int(r.transaction_id)
            for r in df.head(200).itertuples()
        }
        selected_label = st.selectbox("Select transaction (showing up to 200 most recent matches)", list(tx_options.keys()))
        sel_id = tx_options[selected_label]
        tx_record = db.get_transaction_by_id(user_id, sel_id)

        if tx_record:
            e_col, d_col = st.columns([2.2, 1.0], gap="large")
            with e_col:
                with st.form(f"edit_tx_{sel_id}"):
                    r1, r2, r3 = st.columns(3)
                    with r1:
                        new_date = st.date_input("Date", value=date.fromisoformat(tx_record["date"]))
                    with r2:
                        new_amount = st.number_input("Amount (₹)", min_value=0.01, value=float(tx_record["amount"]), step=10.0)
                    with r3:
                        type_idx = TRANSACTION_TYPES.index(tx_record["transaction_type"])
                        new_type = st.selectbox("Type", TRANSACTION_TYPES, index=type_idx)

                    r4, r5 = st.columns([1.6, 1.0])
                    with r4:
                        new_desc = st.text_input("Description", value=tx_record["description"])
                    with r5:
                        new_merchant = st.text_input("Merchant", value=tx_record["merchant"])

                    r6, r7 = st.columns(2)
                    cat_choices = EXPENSE_CATEGORIES if new_type == "Expense" else INCOME_CATEGORIES
                    if tx_record["category"] not in cat_choices:
                        cat_choices = ALL_CATEGORIES
                    with r6:
                        new_cat = st.selectbox("Category", cat_choices, index=cat_choices.index(tx_record["category"]))
                    with r7:
                        pm_idx = PAYMENT_METHODS.index(tx_record["payment_method"])
                        new_pm = st.selectbox("Payment Method", PAYMENT_METHODS, index=pm_idx)

                    if st.form_submit_button("💾 Save Changes", type="primary", use_container_width=True):
                        ok, errs, cleaned = validate_transaction_input(
                            new_date, new_desc, new_amount, new_type, new_cat, new_pm, new_merchant
                        )
                        if not ok:
                            for err in errs:
                                st.error(err)
                        else:
                            updated = db.update_transaction(
                                user_id=user_id,
                                transaction_id=sel_id,
                                date=cleaned["date"],
                                description=cleaned["description"],
                                amount=cleaned["amount"],
                                transaction_type=cleaned["transaction_type"],
                                category=cleaned["category"],
                                payment_method=cleaned["payment_method"],
                                merchant=cleaned["merchant"],
                            )
                            if updated:
                                st.success(f"Transaction #{sel_id} updated.")
                                st.rerun()
                            else:
                                st.error("Unable to update transaction.")

            with d_col:
                st.markdown("#### Danger Zone")
                st.warning(f"Deleting transaction **#{sel_id}** ({format_inr(tx_record['amount'])}) cannot be undone.")
                confirm_del = st.checkbox(f"I confirm deleting transaction #{sel_id}", key=f"chk_del_{sel_id}")
                if st.button("🗑️ Delete Transaction", disabled=not confirm_del, use_container_width=True):
                    if db.delete_transaction(user_id, sel_id):
                        st.success(f"Transaction #{sel_id} deleted.")
                        st.rerun()
                    else:
                        st.error("Delete failed.")

with tab_import:
    st.subheader("Upload Transaction CSV")
    st.markdown(
        """
        **Required columns:** `date`, `description`, `amount`, `transaction_type` (`Income`/`Expense`), `payment_method`  
        **Optional columns:** `category` (leave blank to auto-predict with AI!), `merchant`
        """
    )

    sample_template = pd.DataFrame([
        {
            "date": "2026-12-18",
            "description": "Swiggy lunch biryani order",
            "amount": 420.0,
            "transaction_type": "Expense",
            "category": "",
            "payment_method": "UPI",
            "merchant": "Swiggy",
        },
        {
            "date": "2026-12-19",
            "description": "Uber ride to office",
            "amount": 265.0,
            "transaction_type": "Expense",
            "category": "",
            "payment_method": "UPI",
            "merchant": "Uber",
        },
        {
            "date": "2026-12-01",
            "description": "Monthly salary credit",
            "amount": 75000.0,
            "transaction_type": "Income",
            "category": "Salary",
            "payment_method": "Bank Transfer",
            "merchant": "Employer",
        },
    ])
    st.download_button(
        "📄 Download Sample CSV Template",
        data=sample_template.to_csv(index=False).encode("utf-8"),
        file_name="fintrack_import_template.csv",
        mime="text/csv",
    )

    uploaded = st.file_uploader("Choose a CSV file", type=["csv"])
    auto_cat = st.checkbox("Auto-categorize Expense rows with missing category using AI", value=True)

    if uploaded is not None:
        try:
            raw_df = pd.read_csv(uploaded)
        except Exception as exc:
            st.error(f"Could not read CSV file: {exc}")
            st.stop()

        ok, valid_df, errs = validate_csv_dataframe(raw_df)
        if errs:
            with st.expander(f"⚠️ Validation notes ({len(errs)} row issue(s))", expanded=not ok):
                for e in errs[:25]:
                    st.write(f"- {e}")
                if len(errs) > 25:
                    st.write(f"... and {len(errs) - 25} more.")

        if not ok:
            st.error("Import aborted: no valid rows found in CSV.")
        else:
            if auto_cat and valid_df["needs_ai_category"].any():
                mask = valid_df["needs_ai_category"]
                preds = predict_categories_batch(
                    valid_df.loc[mask, "description"].tolist(),
                    valid_df.loc[mask, "merchant"].tolist(),
                )
                valid_df.loc[mask, "category"] = [p["category"] for p in preds]

            st.success(f"Validated {len(valid_df):,} transaction row(s) ready for import.")
            st.dataframe(valid_df.drop(columns=["needs_ai_category"]).head(20), use_container_width=True, hide_index=True)

            if st.button(f"📥 Import {len(valid_df):,} Transactions", type="primary"):
                rows = valid_df.drop(columns=["needs_ai_category"]).to_dict(orient="records")
                inserted = db.bulk_insert_transactions(user_id, rows)
                st.success(f"Successfully imported {inserted:,} transactions into your private account!")
                st.balloons()
