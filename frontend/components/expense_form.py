"""
frontend/components/expense_form.py
-------------------------------------
Add Expense form component.
"""

import streamlit as st
import requests
from datetime import date
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../.."))
from shared.config import BACKEND_URL


CATEGORIES = [
    "food", "transport", "housing", "utilities", "health",
    "education", "entertainment", "shopping", "subscriptions",
    "personal_care", "travel", "investments", "misc",
]

SUBCATEGORIES = {
    "food": ["groceries", "dining_out", "coffee_tea", "snacks", "delivery_fees", "other"],
    "transport": ["fuel", "public_transport", "cab_ride_hailing", "parking", "other"],
    "housing": ["rent", "maintenance", "repairs", "cleaning", "other"],
    "utilities": ["electricity", "water", "internet", "mobile_phone", "other"],
    "health": ["medicines", "doctor", "insurance", "fitness_gym", "other"],
    "education": ["books", "courses", "online_subscriptions", "other"],
    "entertainment": ["movies", "streaming", "games", "outing", "other"],
    "shopping": ["clothing", "electronics", "accessories", "other"],
    "subscriptions": ["saas_tools", "cloud_ai", "music_video", "other"],
    "personal_care": ["salon", "grooming", "cosmetics", "other"],
    "travel": ["flights", "hotels", "train_bus", "local_transport", "other"],
    "investments": ["mutual_funds", "stocks", "gold", "crypto", "other"],
    "misc": ["uncategorized", "other"],
}


def render_add_expense_form(token: str) -> None:
    """Render the Add Expense form and handle submission."""
    st.subheader("➕ Add New Expense")

    with st.form("add_expense_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            exp_date = st.date_input("📅 Date", value=date.today())
            amount   = st.number_input("💰 Amount (₹)", min_value=0.01, step=1.0, format="%.2f")
        with col2:
            category    = st.selectbox("📂 Category", CATEGORIES)
            subcategory = st.selectbox("📌 Subcategory", SUBCATEGORIES.get(category, ["other"]))

        note = st.text_input("📝 Note (optional)")
        submitted = st.form_submit_button("Add Expense", width='stretch')

    if submitted:
        payload = {
            "date": str(exp_date),
            "amount": amount,
            "category": category,
            "subcategory": subcategory,
            "note": note,
        }
        try:
            resp = requests.post(
                f"{BACKEND_URL}/api/v1/expenses",
                json=payload,
                headers={"Authorization": f"Bearer {token}"},
                timeout=10,
            )
            if resp.status_code in (200, 201):
                st.success(f"✅ Expense added: ₹{amount:,.2f} for {category}")
            else:
                st.error(f"Error: {resp.json().get('detail', resp.text)}")
        except requests.ConnectionError:
            st.error("❌ Cannot connect to backend. Make sure it's running on port 8000.")
