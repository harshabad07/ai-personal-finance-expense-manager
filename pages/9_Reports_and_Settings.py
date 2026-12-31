"""Page 9: Reports and Settings — Exports, Account Security & Persistence Disclosures."""

from datetime import date
import html

import pandas as pd
import streamlit as st

st.set_page_config(page_title="Reports & Settings | FinTrack", page_icon="⚙️", layout="wide")

from database import db
from services import analytics, budget, insights
from services.authentication import change_password
from utils.constants import APP_NAME, DATASET_PATH, MONTH_NAMES
from utils.formatting import format_inr, format_pct
from utils.ui import render_page_header, require_auth
from utils.validators import validate_name

user = require_auth()
user_id = int(user["user_id"])

render_page_header(
    "Reports & Settings",
    "Export financial reports, manage your profile and password, and review privacy & deployment disclosures.",
)

tab_reports, tab_account, tab_privacy = st.tabs([
    "📄 Export Reports",
    "👤 Profile & Security",
    "🔒 Privacy & Deployment Notes",
])

with tab_reports:
    tx_df = db.get_transactions_df(user_id=user_id)
    if tx_df.empty:
        st.info("No transactions yet. Add records or load sample data in the Profile & Security tab to generate reports.")
    else:
        summary = analytics.get_financial_summary(user_id)
        bounds = analytics.get_user_date_bounds(user_id)
        cat_df = analytics.get_category_expenditure(user_id)
        dyn_ins = insights.generate_insights(user_id)

        st.subheader("Downloadable Exports")
        c1, c2 = st.columns(2)
        with c1:
            export_cols = ["transaction_id", "date", "description", "merchant", "transaction_type", "category", "payment_method", "amount"]
            st.download_button(
                "⬇️ Download Complete Transaction History (CSV)",
                data=tx_df[export_cols].to_csv(index=False).encode("utf-8"),
                file_name=f"fintrack_full_history_{date.today().isoformat()}.csv",
                mime="text/csv",
                type="primary",
                use_container_width=True,
            )

        with c2:
            # Build clean printable HTML summary report
            cat_rows_html = "".join(
                f"<tr><td>{html.escape(str(r.category))}</td><td>{int(r.tx_count)}</td>"
                f"<td>{format_inr(r.total_spent)}</td><td>{format_pct(r.share_pct)}</td></tr>"
                for r in cat_df.itertuples()
            )
            ins_rows_html = "".join(
                f"<li><strong>{html.escape(i['title'])}:</strong> {html.escape(i['message'])}</li>"
                for i in dyn_ins[:6]
            )
            report_html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>{APP_NAME} Financial Summary Report</title>
<style>
  body {{ font-family: Arial, sans-serif; max-width: 820px; margin: 24px auto; color: #1A2533; }}
  h1 {{ color: #0F2B46; border-bottom: 3px solid #0E9F6E; padding-bottom: 8px; }}
  .grid {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin: 18px 0; }}
  .card {{ border: 1px solid #E2E8F0; border-top: 4px solid #0F2B46; padding: 12px; border-radius: 8px; }}
  .card small {{ color: #64748B; text-transform: uppercase; font-size: 11px; }}
  .card div {{ font-size: 20px; font-weight: bold; color: #0F2B46; margin-top: 4px; }}
  table {{ width: 100%; border-collapse: collapse; margin-top: 12px; }}
  th, td {{ border: 1px solid #E2E8F0; padding: 8px 10px; text-align: left; font-size: 13px; }}
  th {{ background: #0F2B46; color: #FFFFFF; }}
</style></head><body>
  <h1>{APP_NAME} — Personal Financial Report</h1>
  <p><strong>Account:</strong> {html.escape(user['name'])} ({html.escape(user['email'])})<br/>
  <strong>Period:</strong> {bounds[0]} to {bounds[1]} &nbsp;|&nbsp; <strong>Generated:</strong> {date.today().isoformat()}</p>
  <div class="grid">
    <div class="card"><small>Total Income</small><div>{format_inr(summary['total_income'])}</div></div>
    <div class="card"><small>Total Expenses</small><div>{format_inr(summary['total_expenses'])}</div></div>
    <div class="card"><small>Net Savings</small><div>{format_inr(summary['net_savings'])}</div></div>
    <div class="card"><small>Savings Rate</small><div>{format_pct(summary['savings_rate'])}</div></div>
  </div>
  <h2>Category-Wise Expenditure</h2>
  <table><tr><th>Category</th><th>Transactions</th><th>Total Spent</th><th>Share</th></tr>{cat_rows_html}</table>
  <h2>Key Dynamic Insights</h2><ul>{ins_rows_html}</ul>
  <p style="font-size:12px; color:#64748B; margin-top:24px;">Generated locally by FinTrack (100% open-source, zero external APIs).</p>
</body></html>"""
            st.download_button(
                "📑 Download Executive Summary Report (HTML)",
                data=report_html.encode("utf-8"),
                file_name=f"fintrack_summary_report_{date.today().isoformat()}.html",
                mime="text/html",
                use_container_width=True,
            )

        st.markdown("---")
        st.subheader("Snapshot Preview")
        s1, s2, s3, s4 = st.columns(4)
        s1.metric("Total Income", format_inr(summary["total_income"]))
        s2.metric("Total Expenses", format_inr(summary["total_expenses"]))
        s3.metric("Net Savings", format_inr(summary["net_savings"]))
        s4.metric("Savings Rate", format_pct(summary["savings_rate"]))

        latest_m = int(bounds[1][5:7])
        latest_y = int(bounds[1][:4])
        st.caption(f"Budget snapshot for {MONTH_NAMES[latest_m]} {latest_y}:")
        b_df = budget.get_budget_utilization(user_id, latest_m, latest_y)
        if not b_df.empty:
            st.dataframe(b_df[["category", "monthly_limit", "actual_spent", "remaining", "utilization_pct", "status"]], use_container_width=True, hide_index=True)

with tab_account:
    c_prof, c_pw = st.columns(2, gap="large")
    with c_prof:
        st.subheader("Update Profile")
        with st.form("profile_form"):
            new_name = st.text_input("Display Name", value=user["name"])
            st.text_input("Email Address (read-only)", value=user["email"], disabled=True)
            if st.form_submit_button("Save Profile", type="primary"):
                ok, val = validate_name(new_name)
                if not ok:
                    st.error(val)
                else:
                    if db.update_user_profile(user_id, val):
                        st.session_state["user"]["name"] = val
                        st.success("Profile updated!")
                        st.rerun()

    with c_pw:
        st.subheader("Change Password")
        with st.form("pw_form"):
            cur_pw = st.text_input("Current Password", type="password")
            new_pw = st.text_input("New Password", type="password", placeholder="Min 8 chars, letter + number")
            conf_pw = st.text_input("Confirm New Password", type="password")
            if st.form_submit_button("Update Password", type="primary"):
                ok, msg = change_password(user_id, cur_pw, new_pw, conf_pw)
                if ok:
                    st.success(msg)
                else:
                    st.error(msg)

    st.markdown("---")
    st.subheader("Sample Data & Account Cleanup")
    d1, d2 = st.columns(2)
    with d1:
        st.caption("Load 1 synthetic user profile (~900 transactions) from `data/transactions.csv` to explore all features.")
        if st.button("📥 Load Synthetic Sample Transactions"):
            if DATASET_PATH.exists():
                sdf = pd.read_csv(DATASET_PATH)
                # Pick user_id=2 so new users see a distinct profile from Demo user_id=1
                sample = sdf[sdf["user_id"] == 2].copy()
                rows = sample[["date", "description", "amount", "transaction_type", "category", "payment_method", "merchant"]].to_dict(orient="records")
                cnt = db.bulk_insert_transactions(user_id, rows)
                st.success(f"Loaded {cnt:,} synthetic transactions into your account.")
                st.rerun()
            else:
                st.error("Synthetic dataset file not found.")

    with d2:
        st.caption("Permanently remove all transactions belonging to **your** account only.")
        chk_clear = st.checkbox("I confirm I want to delete all my transactions")
        if st.button("🗑️ Clear My Transactions", disabled=not chk_clear):
            removed = db.delete_all_user_transactions(user_id)
            st.success(f"Deleted {removed:,} transaction(s) from your account.")
            st.rerun()

with tab_privacy:
    st.subheader("Security & Privacy Guarantees")
    st.markdown(
        """
        - **Password Security:** Passwords are never stored in plain text. FinTrack hashes passwords with **PBKDF2-HMAC-SHA256** (random 16-byte salt, 310,000 iterations) and verifies using constant-time comparison (`hmac.compare_digest`).
        - **SQL Injection Prevention:** Every SQLite query uses parameterized placeholders (`?`) and strict `PRAGMA foreign_keys = ON`.
        - **Strict User Data Isolation:** Every read, update, delete, budget query, and ML analysis filters explicitly by the authenticated `user_id`.
        - **Zero Sensitive Banking Data:** FinTrack never asks for bank passwords, UPI PINs, OTPs, CVVs, or card numbers. Data entry uses manual forms or user-uploaded CSV files.
        - **Synthetic Data Disclosure:** The bundled dataset (`data/transactions.csv`) is **100% synthetically generated** for educational and portfolio demonstration purposes and does not represent real customers.
        """
    )

    st.subheader("⚠️ SQLite Persistence Limitation on Streamlit Community Cloud")
    st.warning(
        """
        When deployed to **Streamlit Community Cloud**, the local container filesystem is **ephemeral**:
        any new users, transactions, or budgets written to `data/fintrack.db` may be **reset whenever the app
        sleeps, restarts, or redeploys**.

        **Best practices for cloud deployments:**
        1. Regularly export your transactions using the CSV download button on this page.
        2. Use the bundled demo login for effortless portfolio evaluation.
        3. For durable multi-user production hosting, swap `database/db.py` to a managed free-tier PostgreSQL
           database (e.g., Supabase or Neon) via `st.secrets`.
        """
    )
