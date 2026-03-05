"""
frontend/streamlit_app.py
--------------------------
Main Streamlit application entry point.
Handles login/register and sidebar navigation.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import streamlit as st
import requests

from shared.config import BACKEND_URL, APP_TITLE
from frontend.components.dashboard     import render_dashboard
from frontend.components.expense_form  import render_add_expense_form
from frontend.components.reports       import render_expenses_list, render_analytics
from frontend.components.ai_chat       import render_ai_chat

# ─── Page Configuration ────────────────────────────────────────────────────────
st.set_page_config(
    page_title=APP_TITLE,
    page_icon="💰",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── Custom CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
    /* Premium dark sidebar */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    }
    [data-testid="stSidebar"] * { color: #e0e0e0 !important; }
    [data-testid="stSidebar"] .stRadio label { font-size: 0.95rem; }

    /* Metric cards */
    [data-testid="stMetric"] {
        background: #1e1e2e;
        border-radius: 10px;
        padding: 12px 16px;
        border: 1px solid #333;
    }
    [data-testid="stMetricLabel"] { font-size: 0.78rem; opacity: 0.8; }
    [data-testid="stMetricValue"] { font-size: 1.4rem; font-weight: 700; }

    /* Buttons */
    .stButton > button {
        border-radius: 8px;
        font-weight: 600;
        transition: all 0.2s;
    }
    .stButton > button:hover { transform: translateY(-1px); box-shadow: 0 4px 12px rgba(0,0,0,0.3); }

    /* App background */
    .stApp { background: #0e0e1a; color: #e0e0e0; }

    /* Headers */
    h1, h2, h3 { color: #a78bfa !important; }
</style>
""", unsafe_allow_html=True)


# ─── Session State Initialisation ─────────────────────────────────────────────
def _init_session():
    for key, default in [
        ("token", None),
        ("user_email", None),
        ("page", "Dashboard"),
    ]:
        if key not in st.session_state:
            st.session_state[key] = default


_init_session()


# ─── Auth Helpers ─────────────────────────────────────────────────────────────

def _safe_json(r) -> dict:
    """Safely parse JSON from a response; return empty dict on failure."""
    try:
        return r.json()
    except Exception:
        return {}


def _register(email: str, password: str) -> tuple[bool, str]:
    try:
        r = requests.post(
            f"{BACKEND_URL}/api/v1/auth/register",
            json={"email": email, "password": password},
            timeout=10,
        )
        if r.status_code == 201:
            return True, "Registered successfully! Please log in."
        detail = _safe_json(r).get("detail", f"Registration failed (HTTP {r.status_code}).")
        return False, detail
    except requests.ConnectionError:
        return False, "❌ Cannot connect to backend on port 8000."
    except Exception as e:
        return False, f"❌ Unexpected error: {e}"


def _login(email: str, password: str) -> tuple[bool, str]:
    try:
        r = requests.post(
            f"{BACKEND_URL}/api/v1/auth/login",
            json={"email": email, "password": password},
            timeout=10,
        )
        if r.status_code == 200:
            data = _safe_json(r)
            st.session_state.token = data.get("access_token", "")
            st.session_state.user_email = email
            return True, "Login successful!"
        detail = _safe_json(r).get("detail", f"Login failed (HTTP {r.status_code}).")
        return False, detail
    except requests.ConnectionError:
        return False, "❌ Cannot connect to backend on port 8000."
    except Exception as e:
        return False, f"❌ Unexpected error: {e}"


# ─── Auth Page ────────────────────────────────────────────────────────────────

def render_auth_page():
    """Login and Registration screens."""
    st.markdown("<h1 style='text-align:center'>💰 AI Expense Tracker</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align:center;opacity:0.7'>Your personal AI-powered finance assistant</p>",
                unsafe_allow_html=True)
    st.divider()

    tab_login, tab_register = st.tabs(["🔑 Login", "📝 Register"])

    with tab_login:
        st.subheader("Welcome back!")
        with st.form("login_form"):
            email    = st.text_input("Email",    placeholder="you@example.com")
            password = st.text_input("Password", type="password")
            if st.form_submit_button("Login", width='stretch'):
                if email and password:
                    ok, msg = _login(email, password)
                    if ok:
                        st.success(msg)
                    else:
                        st.error(msg)
                    if ok:
                        st.rerun()
                else:
                    st.warning("Please enter email and password.")

    with tab_register:
        st.subheader("Create your account")
        with st.form("register_form"):
            email    = st.text_input("Email",           placeholder="you@example.com", key="r_email")
            password = st.text_input("Password",        type="password",               key="r_pass")
            confirm  = st.text_input("Confirm Password",type="password",               key="r_conf")
            if st.form_submit_button("Create Account", width='stretch'):
                if not (email and password):
                    st.warning("Please fill in all fields.")
                elif password != confirm:
                    st.error("Passwords do not match.")
                else:
                    ok, msg = _register(email, password)
                    if ok:
                        st.success(msg)
                    else:
                        st.error(msg)


# ─── Main App (Authenticated) ──────────────────────────────────────────────────

def render_main_app():
    """Main app layout with sidebar navigation and page routing."""
    token = st.session_state.token

    # ── Sidebar ────────────────────────────────────────────────────────────────
    with st.sidebar:
        st.markdown(f"<h2>💰 Expense AI</h2>", unsafe_allow_html=True)
        st.caption(f"👤 {st.session_state.user_email}")
        st.divider()

        NAV_OPTIONS = {
            "📊 Dashboard":       "Dashboard",
            "➕ Add Expense":     "Add Expense",
            "🧾 Expenses":        "Expenses",
            "⚖️ Budgets & Salary":"Budgets",
            "📈 Analytics":       "Analytics",
            "🤖 AI Assistant":    "AI Chat",
        }

        selected = st.radio(
            "Navigation",
            list(NAV_OPTIONS.keys()),
            label_visibility="collapsed",
        )
        st.session_state.page = NAV_OPTIONS[selected]

        st.divider()

        # ── Salary quick-set ───────────────────────────────────────────────────
        with st.expander("💵 Set Salary"):
            from datetime import date
            m = st.number_input("Month", 1, 12, date.today().month, key="sal_m")
            y = st.number_input("Year",  2020, 2030, date.today().year, key="sal_y")
            a = st.number_input("Amount (₹)", min_value=0.0, step=1000.0, key="sal_a")
            if st.button("Save Salary", key="sal_btn"):
                try:
                    r = requests.post(
                        f"{BACKEND_URL}/api/v1/salary",
                        json={"month": int(m), "year": int(y), "amount": float(a)},
                        headers={"Authorization": f"Bearer {token}"},
                        timeout=10,
                    )
                    if r.ok:
                        st.success("Salary saved!")
                    else:
                        st.error(str(r.text))
                except Exception as e:
                    st.error(str(e))

        st.divider()
        if st.button("🚪 Logout", width='stretch'):
            st.session_state.token = None
            st.session_state.user_email = None
            st.rerun()

    # ── Page Routing ───────────────────────────────────────────────────────────
    page = st.session_state.page

    if page == "Dashboard":
        render_dashboard(token)

    elif page == "Add Expense":
        render_add_expense_form(token)

    elif page == "Expenses":
        render_expenses_list(token)

    elif page == "Budgets":
        _render_budgets_page(token)

    elif page == "Analytics":
        render_analytics(token)

    elif page == "AI Chat":
        render_ai_chat(token)


def _render_budgets_page(token: str) -> None:
    """Budget and savings goals page."""
    st.subheader("⚖️ Budgets & Savings")
    tabs = st.tabs(["📋 Set Budget", "🎯 Savings Goals"])

    with tabs[0]:
        st.markdown("#### Set Category Budget")
        CATS = [
            "food", "transport", "housing", "utilities", "health",
            "education", "entertainment", "shopping", "travel", "misc",
        ]
        with st.form("budget_form"):
            from datetime import date
            cat    = st.selectbox("Category", CATS)
            amount = st.number_input("Budget Amount (₹)", min_value=0.0, step=100.0)
            month  = st.number_input("Month", 1, 12, date.today().month)
            year   = st.number_input("Year", 2020, 2030, date.today().year)
            if st.form_submit_button("Set Budget", width='stretch'):
                r = requests.post(
                    f"{BACKEND_URL}/api/v1/budget",
                    json={"category": cat, "month": int(month), "year": int(year), "amount": float(amount)},
                    headers={"Authorization": f"Bearer {token}"},
                    timeout=10,
                )
                if r.ok:
                    st.success("Budget set!")
                else:
                    st.error(str(r.text))

    with tabs[1]:
        st.markdown("#### Add Savings Goal")
        with st.form("goal_form"):
            name   = st.text_input("Goal Name", placeholder="e.g. Emergency Fund")
            target = st.number_input("Target Amount (₹)", min_value=0.0, step=1000.0)
            tdate  = st.date_input("Target Date")
            if st.form_submit_button("Add Goal", width='stretch'):
                r = requests.post(
                    f"{BACKEND_URL}/api/v1/savings/goal",
                    json={"goal_name": name, "target_amount": float(target), "target_date": str(tdate)},
                    headers={"Authorization": f"Bearer {token}"},
                    timeout=10,
                )
                if r.ok:
                    st.success("Goal added!")
                else:
                    st.error(str(r.text))

        st.divider()
        st.markdown("#### Your Savings Goals")
        goals = requests.get(
            f"{BACKEND_URL}/api/v1/savings/goals",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10,
        )
        if goals.ok and goals.json():
            import pandas as pd
            df = pd.DataFrame(goals.json())[["goal_name", "target_amount", "target_date"]]
            df["target_amount"] = df["target_amount"].apply(lambda x: f"₹{x:,.2f}")
            df.columns = ["Goal", "Target", "Date"]
            st.dataframe(df, width='stretch', hide_index=True)
        else:
            st.info("No savings goals set yet.")


# ─── Entry Point ──────────────────────────────────────────────────────────────
if st.session_state.token:
    render_main_app()
else:
    render_auth_page()
