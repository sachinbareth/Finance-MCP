"""
frontend/components/reports.py
--------------------------------
Expenses list and analytics reports page.
"""

import streamlit as st
import requests
import pandas as pd
from datetime import date, timedelta
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from shared.config import BACKEND_URL
from frontend.components.charts import render_chart


def _get(path, token, params=None):
    try:
        r = requests.get(
            f"{BACKEND_URL}/api/v1{path}",
            headers={"Authorization": f"Bearer {token}"},
            params=params or {},
            timeout=10,
        )
        return r.json() if r.ok else []
    except Exception:
        return []


def _delete(path, token):
    try:
        r = requests.delete(
            f"{BACKEND_URL}/api/v1{path}",
            headers={"Authorization": f"Bearer {token}"},
            timeout=10,
        )
        return r.status_code == 204
    except Exception:
        return False


def render_expenses_list(token: str) -> None:
    """Expense list with filter, delete, and summary."""
    st.subheader("🧾 Expense List")

    col1, col2 = st.columns(2)
    with col1:
        start = st.date_input("From", value=date.today().replace(day=1))
    with col2:
        end = st.date_input("To", value=date.today())

    data = _get("/expenses", token, {"start_date": str(start), "end_date": str(end)})

    if not data:
        st.info("No expenses found for the selected date range.")
        return

    df = pd.DataFrame(data)[["id", "date", "category", "subcategory", "amount", "note"]]
    df["amount"] = df["amount"].apply(lambda x: f"₹{x:,.2f}")
    df.columns = ["ID", "Date", "Category", "Subcategory", "Amount", "Note"]

    st.dataframe(df, width='stretch', hide_index=True)

    st.markdown(f"**Total: ₹{sum(r['amount'] for r in data):,.2f}** across {len(data)} transactions")

    # ── Delete expense ─────────────────────────────────────────────────────────
    st.divider()
    st.markdown("##### 🗑️ Delete an Expense")
    del_id = st.number_input("Enter Expense ID to delete", min_value=1, step=1)
    if st.button("Delete", type="secondary"):
        if _delete(f"/expenses/{int(del_id)}", token):
            st.success(f"Expense {del_id} deleted.")
            st.rerun()
        else:
            st.error("Could not delete. Check the ID.")


def render_analytics(token: str) -> None:
    """Analytics page: top categories, monthly summary, budget status."""
    st.subheader("📊 Analytics")

    today = date.today()
    month, year = today.month, today.year

    tabs = st.tabs(["📂 Top Categories", "📅 Monthly Summary", "⚖️ Budget Status"])

    with tabs[0]:
        st.markdown("#### Top Spending Categories (This Month)")
        start = today.replace(day=1).isoformat()
        end = today.isoformat()
        data = _get("/analytics/top-categories", token,
                    {"start_date": start, "end_date": end, "limit": 10})
        if data:
            df = pd.DataFrame(data)
            df["total_spent"] = df["total_spent"].apply(lambda x: f"₹{x:,.2f}")
            df.columns = ["Category", "Total Spent"]
            st.dataframe(df, width='stretch', hide_index=True)
        else:
            st.info("No data yet.")

    with tabs[1]:
        st.markdown("#### Monthly Expense Summary")
        yr = st.number_input("Year", value=year, min_value=2020, max_value=2030)
        data = _get("/analytics/monthly-summary", token, {"year": yr})
        if data:
            chart_data = {"chart_type": "bar", "title": f"Monthly Spending {yr}", "data": data}
            render_chart(chart_data)
            df = pd.DataFrame(data)
            df["total_expense"] = df["total_expense"].apply(lambda x: f"₹{x:,.2f}")
            df.columns = ["Month", "Total Expense"]
            st.dataframe(df, width='stretch', hide_index=True)
        else:
            st.info("No data yet.")

    with tabs[2]:
        st.markdown("#### Budget Status")
        m = st.slider("Month", 1, 12, month)
        y = st.number_input("Year ", value=year, min_value=2020, max_value=2030)
        data = _get("/budget/status", token, {"month": m, "year": y})
        if data:
            df = pd.DataFrame(data)
            df["budget"]    = df["budget"].apply(lambda x: f"₹{x:,.2f}")
            df["spent"]     = df["spent"].apply(lambda x: f"₹{x:,.2f}")
            df["remaining"] = df["remaining"].apply(lambda x: f"₹{x:,.2f}")
            df.columns = ["Category", "Budget", "Spent", "Remaining"]
            st.dataframe(df, width='stretch', hide_index=True)
        else:
            st.info("No budget data set.")
