"""Shared UI styling, layout components, navigation, and session guard for FinTrack."""

import html
from typing import Optional

import streamlit as st

from utils.constants import APP_NAME, COLORS

PAGES = [
    ("Overview Dashboard", "📊", "pages/1_Overview_Dashboard.py"),
    ("Transactions", "💳", "pages/2_Transactions.py"),
    ("Add Transaction", "➕", "pages/3_Add_Transaction.py"),
    ("Budget Planner", "🎯", "pages/4_Budget_Planner.py"),
    ("AI Categorization", "🤖", "pages/5_AI_Categorization.py"),
    ("Spending Analytics", "📈", "pages/6_Spending_Analytics.py"),
    ("Unusual Spending", "🛡️", "pages/7_Unusual_Spending.py"),
    ("Expense Forecasting", "🔮", "pages/8_Expense_Forecasting.py"),
    ("Reports & Settings", "⚙️", "pages/9_Reports_and_Settings.py"),
]


def inject_custom_css() -> None:
    """Apply FinTrack's fintech visual system (Clean White, Navy Blue, Emerald Green)."""
    st.markdown(
        f"""
        <style>
            /* Global canvas & typography */
            .stApp {{
                background-color: {COLORS['white']};
                color: #1A2533;
            }}
            .block-container {{
                padding-top: 1.5rem;
                padding-bottom: 2.5rem;
                max-width: 1320px;
            }}
            h1, h2, h3 {{
                color: {COLORS['navy']} !important;
                letter-spacing: -0.02em;
            }}

            /* Sidebar styling */
            section[data-testid="stSidebar"] {{
                background-color: {COLORS['navy']};
                border-right: 1px solid #0B2034;
            }}
            section[data-testid="stSidebar"] * {{
                color: #E2E8F0;
            }}
            section[data-testid="stSidebar"] .stButton button {{
                background-color: rgba(255, 255, 255, 0.08);
                border: 1px solid rgba(255, 255, 255, 0.16);
                color: #FFFFFF !important;
                border-radius: 8px;
                font-weight: 500;
                transition: all 0.15s ease;
            }}
            section[data-testid="stSidebar"] .stButton button:hover {{
                background-color: {COLORS['emerald']};
                border-color: {COLORS['emerald']};
            }}
            section[data-testid="stSidebar"] a {{
                text-decoration: none !important;
                padding: 0.48rem 0.7rem;
                border-radius: 8px;
                margin-bottom: 0.15rem;
                transition: background-color 0.15s ease;
            }}
            section[data-testid="stSidebar"] a:hover {{
                background-color: rgba(255, 255, 255, 0.11);
            }}
            section[data-testid="stSidebar"] a[aria-current="page"] {{
                background-color: {COLORS['emerald']} !important;
                color: #FFFFFF !important;
                font-weight: 600;
            }}

            /* Brand badge */
            .fs-brand {{
                padding: 0.4rem 0 0.9rem 0;
                border-bottom: 1px solid rgba(255, 255, 255, 0.14);
                margin-bottom: 0.9rem;
            }}
            .fs-brand-title {{
                font-size: 1.45rem;
                font-weight: 800;
                color: #FFFFFF !important;
                letter-spacing: -0.02em;
                margin: 0;
                line-height: 1.2;
            }}
            .fs-brand-accent {{
                color: #34D399 !important;
            }}
            .fs-brand-sub {{
                font-size: 0.74rem;
                color: #94A3B8 !important;
                margin-top: 0.2rem;
            }}

            /* Page header banner */
            .fs-page-header {{
                background: linear-gradient(135deg, {COLORS['navy']} 0%, {COLORS['navy_light']} 100%);
                color: #FFFFFF;
                padding: 1.15rem 1.5rem;
                border-radius: 14px;
                margin-bottom: 1.25rem;
                box-shadow: 0 4px 14px rgba(15, 43, 70, 0.12);
            }}
            .fs-page-header h2 {{
                color: #FFFFFF !important;
                margin: 0 0 0.2rem 0;
                font-size: 1.45rem;
                font-weight: 700;
            }}
            .fs-page-header p {{
                color: #CBD5E1;
                margin: 0;
                font-size: 0.88rem;
            }}

            /* KPI Cards */
            .fs-kpi-card {{
                background: #FFFFFF;
                border: 1px solid {COLORS['border']};
                border-top: 4px solid {COLORS['navy']};
                border-radius: 12px;
                padding: 1.05rem 1.15rem;
                box-shadow: 0 2px 8px rgba(15, 43, 70, 0.04);
                height: 100%;
            }}
            .fs-kpi-card.emerald {{ border-top-color: {COLORS['emerald']}; }}
            .fs-kpi-card.crimson {{ border-top-color: {COLORS['crimson']}; }}
            .fs-kpi-card.amber   {{ border-top-color: {COLORS['amber']}; }}
            .fs-kpi-label {{
                font-size: 0.76rem;
                font-weight: 600;
                text-transform: uppercase;
                letter-spacing: 0.05em;
                color: {COLORS['muted']};
                margin-bottom: 0.35rem;
            }}
            .fs-kpi-value {{
                font-size: 1.55rem;
                font-weight: 800;
                color: {COLORS['navy']};
                line-height: 1.2;
            }}
            .fs-kpi-sub {{
                font-size: 0.78rem;
                color: {COLORS['slate']};
                margin-top: 0.32rem;
            }}

            /* Insight cards */
            .fs-insight {{
                padding: 0.8rem 1rem;
                border-radius: 10px;
                border-left: 4px solid {COLORS['navy']};
                background: {COLORS['bg_soft']};
                margin-bottom: 0.6rem;
            }}
            .fs-insight.success {{ border-left-color: {COLORS['emerald']}; background: {COLORS['emerald_light']}; }}
            .fs-insight.warning {{ border-left-color: {COLORS['amber']}; background: {COLORS['amber_light']}; }}
            .fs-insight.danger  {{ border-left-color: {COLORS['crimson']}; background: {COLORS['crimson_light']}; }}
            .fs-insight-title {{
                font-weight: 700;
                font-size: 0.88rem;
                color: {COLORS['navy']};
                margin-bottom: 0.15rem;
            }}
            .fs-insight-body {{
                font-size: 0.84rem;
                color: #334155;
            }}

            /* Primary CTA buttons */
            .stButton button[kind="primary"] {{
                background-color: {COLORS['emerald']};
                border-color: {COLORS['emerald']};
                color: #FFFFFF;
                font-weight: 600;
                border-radius: 8px;
            }}
            .stButton button[kind="primary"]:hover {{
                background-color: #057A55;
                border-color: #057A55;
            }}

            /* Empty state */
            .fs-empty {{
                text-align: center;
                padding: 2.2rem 1.2rem;
                background: {COLORS['bg_soft']};
                border: 1px dashed #CBD5E1;
                border-radius: 12px;
                color: {COLORS['slate']};
                margin: 0.8rem 0;
            }}
            .fs-empty h4 {{
                color: {COLORS['navy']};
                margin-bottom: 0.35rem;
            }}
            .fs-synthetic-pill {{
                display: inline-block;
                background: #E6F7F1;
                color: #065F46;
                border: 1px solid #A7F3D0;
                padding: 0.18rem 0.55rem;
                border-radius: 999px;
                font-size: 0.72rem;
                font-weight: 600;
            }}

            /* Responsive tweaks for smaller screens */
            @media (max-width: 768px) {{
                .block-container {{ padding: 0.8rem 0.9rem; }}
                .fs-kpi-value {{ font-size: 1.25rem; }}
            }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str) -> None:
    safe_title = html.escape(title)
    safe_sub = html.escape(subtitle)
    st.markdown(
        f"""
        <div class="fs-page-header">
            <h2>{safe_title}</h2>
            <p>{safe_sub}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_kpi_card(label: str, value: str, subtitle: str = "", accent: str = "navy") -> None:
    cls = accent if accent in ("navy", "emerald", "crimson", "amber") else "navy"
    safe_lbl = html.escape(label)
    safe_val = html.escape(value)
    safe_sub = html.escape(subtitle)
    st.markdown(
        f"""
        <div class="fs-kpi-card {cls}">
            <div class="fs-kpi-label">{safe_lbl}</div>
            <div class="fs-kpi-value">{safe_val}</div>
            <div class="fs-kpi-sub">{safe_sub}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_insight_card(level: str, title: str, message: str) -> None:
    cls = level if level in ("info", "success", "warning", "danger") else "info"
    st.markdown(
        f"""
        <div class="fs-insight {cls}">
            <div class="fs-insight-title">{html.escape(title)}</div>
            <div class="fs-insight-body">{html.escape(message)}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_empty_state(title: str, message: str) -> None:
    st.markdown(
        f"""
        <div class="fs-empty">
            <h4>{html.escape(title)}</h4>
            <p>{html.escape(message)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar() -> None:
    """Render branded navigation sidebar with user session info and logout."""
    user = st.session_state.get("user")
    with st.sidebar:
        st.markdown(
            f"""
            <div class="fs-brand">
                <div class="fs-brand-title">Fin<span class="fs-brand-accent">Track</span></div>
                <div class="fs-brand-sub">AI Personal Finance &amp; Analytics</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if user:
            st.markdown(
                f"<div style='font-size:0.82rem; color:#CBD5E1; margin-bottom:0.8rem;'>"
                f"Signed in as<br/><strong style='color:#FFFFFF;'>{html.escape(user['name'])}</strong>"
                f"</div>",
                unsafe_allow_html=True,
            )
            for label, icon, path in PAGES:
                st.page_link(path, label=label, icon=icon)

            st.markdown("<hr style='border-color:rgba(255,255,255,0.14); margin:0.9rem 0;'/>", unsafe_allow_html=True)
            if st.button("🚪 Sign Out", use_container_width=True, key="sidebar_logout_btn"):
                st.session_state.pop("user", None)
                st.switch_page("app.py")
        else:
            st.page_link("app.py", label="Sign In / Register", icon="🔐")
            st.caption("Built with Python, SQL, pandas, scikit-learn & Streamlit. No bank credentials required.")


def require_auth() -> Optional[dict]:
    """Enforce authentication on every inner page and render shared layout."""
    inject_custom_css()
    render_sidebar()
    user = st.session_state.get("user")
    if not user:
        render_page_header(f"{APP_NAME} — Authentication Required", "Please sign in to access your private financial workspace.")
        st.info("Your session is not active. Go to the Sign In / Register page to continue.")
        if st.button("Go to Sign In", type="primary"):
            st.switch_page("app.py")
        st.stop()
    return user
