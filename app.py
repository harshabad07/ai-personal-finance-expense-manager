"""FinTrack — Main Entry Point & Authentication Page (Login / Registration)."""

import streamlit as st

st.set_page_config(
    page_title="FinTrack — AI Personal Finance",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

from database import db
from services.authentication import (
    authenticate_user,
    ensure_demo_user_seeded,
    register_user,
)
from utils.constants import (
    APP_NAME,
    APP_TAGLINE,
    DEMO_USER_EMAIL,
    DEMO_USER_PASSWORD,
)
from utils.ui import inject_custom_css, render_page_header, render_sidebar


def bootstrap_app() -> None:
    """Initialize SQLite schema and seed the synthetic demo account once."""
    db.init_db()
    if not st.session_state.get("_demo_seeded"):
        ensure_demo_user_seeded()
        st.session_state["_demo_seeded"] = True


def main() -> None:
    bootstrap_app()
    inject_custom_css()
    render_sidebar()

    # If user is already logged in, offer quick jump or overview
    if st.session_state.get("user"):
        user = st.session_state["user"]
        render_page_header(
            f"Welcome back, {user['name']}",
            f"{APP_NAME} — {APP_TAGLINE}",
        )
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown(
                """<div class='fs-kpi-card emerald'>
                    <div class='fs-kpi-label'>Quick Access</div>
                    <div class='fs-kpi-value'>Dashboard</div>
                    <div class='fs-kpi-sub'>KPIs, trends, budgets &amp; dynamic insights</div>
                </div>""",
                unsafe_allow_html=True,
            )
            if st.button("Open Overview Dashboard", type="primary", use_container_width=True):
                st.switch_page("pages/1_Overview_Dashboard.py")
        with c2:
            st.markdown(
                """<div class='fs-kpi-card navy'>
                    <div class='fs-kpi-label'>Track Money</div>
                    <div class='fs-kpi-value'>Transactions</div>
                    <div class='fs-kpi-sub'>Add, edit, delete, search &amp; import CSV</div>
                </div>""",
                unsafe_allow_html=True,
            )
            if st.button("Manage Transactions", use_container_width=True):
                st.switch_page("pages/2_Transactions.py")
        with c3:
            st.markdown(
                """<div class='fs-kpi-card amber'>
                    <div class='fs-kpi-label'>Machine Learning</div>
                    <div class='fs-kpi-value'>AI Insights</div>
                    <div class='fs-kpi-sub'>NLP categorization, anomalies &amp; forecasts</div>
                </div>""",
                unsafe_allow_html=True,
            )
            if st.button("Explore AI Categorization", use_container_width=True):
                st.switch_page("pages/5_AI_Categorization.py")
        return

    # Public Landing + Auth Layout
    left_col, right_col = st.columns([1.2, 1.0], gap="large")

    with left_col:
        st.markdown(
            f"""
            <div style="background:linear-gradient(135deg,#0F2B46 0%,#1D466E 100%);
                        color:#FFFFFF; padding:2.3rem 2.1rem; border-radius:18px;
                        box-shadow:0 10px 28px rgba(15,43,70,0.16);">
                <span style="display:inline-block; background:rgba(14,159,110,0.22);
                             border:1px solid #34D399; color:#A7F3D0; font-size:0.74rem;
                             font-weight:700; padding:0.25rem 0.7rem; border-radius:999px;
                             letter-spacing:0.05em; text-transform:uppercase;">
                    Python • SQL • NLP • Machine Learning
                </span>
                <h1 style="color:#FFFFFF !important; font-size:2.45rem; font-weight:800;
                           margin:0.9rem 0 0.45rem 0; line-height:1.12;">
                    Fin<span style="color:#34D399;">Track</span>
                </h1>
                <p style="color:#CBD5E1; font-size:1.05rem; margin-bottom:1.4rem; line-height:1.55;">
                    {APP_TAGLINE}. Track every rupee, auto-categorize expenses with NLP,
                    catch unusual spending early, and forecast future budgets privately.
                </p>
                <div style="display:grid; grid-template-columns:1fr 1fr; gap:0.85rem; margin-top:1.1rem;">
                    <div style="background:rgba(255,255,255,0.08); border-radius:10px; padding:0.8rem 0.95rem;">
                        <strong style="color:#34D399;">🤖 NLP Auto-Categorization</strong><br/>
                        <span style="font-size:0.82rem; color:#CBD5E1;">TF-IDF pipeline across 12 expense categories</span>
                    </div>
                    <div style="background:rgba(255,255,255,0.08); border-radius:10px; padding:0.8rem 0.95rem;">
                        <strong style="color:#34D399;">🛡️ Anomaly Detection</strong><br/>
                        <span style="font-size:0.82rem; color:#CBD5E1;">Isolation Forest flags unusual spending</span>
                    </div>
                    <div style="background:rgba(255,255,255,0.08); border-radius:10px; padding:0.8rem 0.95rem;">
                        <strong style="color:#34D399;">🎯 Smart Budgets &amp; Alerts</strong><br/>
                        <span style="font-size:0.82rem; color:#CBD5E1;">80% warnings &amp; SQL utilization tracking</span>
                    </div>
                    <div style="background:rgba(255,255,255,0.08); border-radius:10px; padding:0.8rem 0.95rem;">
                        <strong style="color:#34D399;">🔮 Expense Forecasting</strong><br/>
                        <span style="font-size:0.82rem; color:#CBD5E1;">Time-based validation with MAE &amp; RMSE</span>
                    </div>
                </div>
                <p style="font-size:0.78rem; color:#94A3B8; margin-top:1.4rem; margin-bottom:0;">
                    🔒 Privacy first: No bank logins, OTPs, or card numbers collected.
                    Built with Python, Streamlit, SQLite, Scikit-learn &amp; Plotly.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with right_col:
        tab_login, tab_register = st.tabs(["🔐 Sign In", "📝 Create Account"])

        with tab_login:
            with st.form("login_form", clear_on_submit=False):
                st.subheader("Sign in to your account")
                email = st.text_input("Email Address", placeholder="you@example.com")
                password = st.text_input("Password", type="password", placeholder="Enter your password")
                submitted = st.form_submit_button("Sign In", type="primary", use_container_width=True)
                if submitted:
                    ok, user, msg = authenticate_user(email, password)
                    if ok and user:
                        st.session_state["user"] = user
                        st.success(msg)
                        st.switch_page("pages/1_Overview_Dashboard.py")
                    else:
                        st.error(msg)

            st.markdown("---")
            st.markdown(
                "<span class='fs-synthetic-pill'>Synthetic Demo Dataset</span>",
                unsafe_allow_html=True,
            )
            st.caption(
                f"Try FinTrack instantly with a pre-loaded synthetic Indian finance profile "
                f"(`{DEMO_USER_EMAIL}` / `{DEMO_USER_PASSWORD}`)."
            )
            if st.button("🚀 Launch Demo Dashboard", use_container_width=True):
                ok, user, msg = authenticate_user(DEMO_USER_EMAIL, DEMO_USER_PASSWORD)
                if ok and user:
                    st.session_state["user"] = user
                    st.switch_page("pages/1_Overview_Dashboard.py")
                else:
                    st.error(f"Could not sign into demo account: {msg}")

        with tab_register:
            with st.form("register_form", clear_on_submit=False):
                st.subheader("Create your FinTrack account")
                reg_name = st.text_input("Full Name", placeholder="e.g., Priya Nair")
                reg_email = st.text_input("Email Address", placeholder="priya@example.com")
                reg_pw = st.text_input(
                    "Password",
                    type="password",
                    placeholder="Min. 8 chars, include letter & number",
                )
                reg_pw2 = st.text_input("Confirm Password", type="password", placeholder="Re-enter password")
                reg_submit = st.form_submit_button("Create Account", type="primary", use_container_width=True)
                if reg_submit:
                    ok, user, msg = register_user(reg_name, reg_email, reg_pw, reg_pw2)
                    if ok and user:
                        st.session_state["user"] = user
                        st.success(msg)
                        st.switch_page("pages/1_Overview_Dashboard.py")
                    else:
                        st.error(msg)

            st.info("Passwords are secured using salted PBKDF2-HMAC-SHA256 hashing. Your financial data stays isolated to your account.")


if __name__ == "__main__":
    main()
