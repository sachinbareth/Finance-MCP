"""
frontend/components/dashboard.py
----------------------------------
Dashboard page: KPI cards + 4 charts.
"""

import streamlit as st
import requests
from datetime import date as _date
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from shared.config import BACKEND_URL
from frontend.components.charts import render_chart


def _get(path: str, token: str, params: dict = None):
    """Helper for authenticated GET requests."""
    try:
        resp = requests.get(
            f"{BACKEND_URL}/api/v1{path}",
            headers={"Authorization": f"Bearer {token}"},
            params=params or {},
            timeout=10,
        )
        return resp.json() if resp.ok else None
    except Exception:
        return None


def render_dashboard(token: str) -> None:
    """Render the main dashboard page."""
    today = _date.today()
    month, year = today.month, today.year
    first_day = today.replace(day=1).isoformat()
    today_str = today.isoformat()

    st.title("📊 Dashboard")
    st.caption(f"Overview for {today.strftime('%B %Y')}")

    # ── KPI Cards ──────────────────────────────────────────────────────────────
    salary_data  = _get("/salary", token, {"month": month, "year": year})
    savings_data = _get("/savings/progress", token, {"month": month, "year": year})
    alerts_data  = _get("/analytics/alerts", token, {"month": month, "year": year})
    top_data     = _get("/analytics/top-categories", token,
                        {"start_date": first_day, "end_date": today_str, "limit": 1})

    salary   = salary_data.get("salary", 0)   if salary_data   else 0
    expenses = savings_data.get("expenses", 0) if savings_data  else 0
    saved    = savings_data.get("saved", 0)    if savings_data  else 0
    alerts   = len(alerts_data)                if alerts_data   else 0
    top_cat  = top_data[0]["category"]         if top_data      else "—"

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("💵 Salary",        f"₹{salary:,.0f}")
    c2.metric("💸 Expenses",      f"₹{expenses:,.0f}")
    c3.metric("💰 Saved",         f"₹{saved:,.0f}")
    c4.metric("🚨 Budget Alerts", alerts, delta_color="inverse")
    c5.metric("🏆 Top Category",  top_cat)

    st.divider()

    # ── Charts ─────────────────────────────────────────────────────────────────
    col_l, col_r = st.columns(2)

    with col_l:
        st.markdown("#### 📅 Monthly Spending")
        bar_data = _get("/charts/monthly-spending", token, {"year": year})
        if bar_data:
            render_chart(bar_data)
        else:
            st.info("No monthly data yet.")

    with col_r:
        st.markdown("#### 🥧 Category Breakdown")
        pie_data = _get("/charts/category-pie", token,
                        {"start_date": first_day, "end_date": today_str})
        if pie_data:
            render_chart(pie_data)
        else:
            st.info("No category data yet.")

    col_l2, col_r2 = st.columns(2)

    with col_l2:
        st.markdown("#### 📈 Expense Trend")
        trend_data = _get("/charts/expense-trend", token, {"year": year})
        if trend_data:
            render_chart(trend_data)
        else:
            st.info("No trend data yet.")

    with col_r2:
        st.markdown("#### ⚖️ Budget vs Spending")
        bvs_data = _get("/charts/budget-vs-spending", token,
                        {"month": month, "year": year})
        if bvs_data:
            render_chart(bvs_data)
        else:
            st.info("Set budgets to see this chart.")

    # ── Budget Alerts Section ─────────────────────────────────────────────────
    if alerts_data:
        st.divider()
        st.markdown("#### 🚨 Budget Alerts")
        for alert in alerts_data:
            st.warning(
                f"**{alert['category']}**: spent ₹{alert['spent']:,.2f} "
                f"/ budget ₹{alert['budget']:,.2f}"
            )
