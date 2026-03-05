"""
frontend/components/charts.py
-------------------------------
Chart rendering logic.
Inspects chart_type from API response and renders with Plotly.
"""

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import pandas as pd


def render_chart(chart: dict) -> None:
    """
    Entry point for rendering any chart returned by the API.
    Dispatches based on chart_type and shape of data.
    """
    chart_type = chart.get("chart_type", "")
    title = chart.get("title", "Chart")

    # ── Bar chart: monthly-spending or budget-vs-spending ──────────────────────
    if chart_type == "bar":
        # Budget vs Spending (has 'categories', 'budget', 'spent')
        if chart.get("categories") and chart.get("budget") is not None:
            _render_grouped_bar(chart, title)
        # Monthly spending (has 'data' list of {month, total_expense})
        elif chart.get("data"):
            _render_bar_from_data(chart["data"], title)

    # ── Pie chart ─────────────────────────────────────────────────────────────
    elif chart_type == "pie":
        _render_pie(chart, title)

    # ── Line chart ────────────────────────────────────────────────────────────
    elif chart_type == "line":
        if chart.get("data"):
            _render_line_from_data(chart["data"], title)

    else:
        st.warning(f"Unknown chart type: {chart_type}")


def _render_bar_from_data(data: list, title: str) -> None:
    """Bar chart from list of {month/label, total_expense}."""
    if not data:
        st.info("No data available for this chart.")
        return
    df = pd.DataFrame(data)
    x_col = [c for c in df.columns if c != "total_expense"][0]
    fig = px.bar(
        df, x=x_col, y="total_expense",
        title=title,
        labels={x_col: x_col.capitalize(), "total_expense": "Amount (₹)"},
        color="total_expense",
        color_continuous_scale="Blues",
    )
    fig.update_layout(showlegend=False, plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, width='stretch')


def _render_grouped_bar(chart: dict, title: str) -> None:
    """Grouped bar chart for budget vs spending."""
    categories = chart.get("categories", [])
    budget = chart.get("budget", [])
    spent = chart.get("spent", [])

    if not categories:
        st.info("No budget data available.")
        return

    fig = go.Figure(data=[
        go.Bar(name="Budget", x=categories, y=budget,
               marker_color="#4CAF50", opacity=0.85),
        go.Bar(name="Spent",  x=categories, y=spent,
               marker_color="#F44336", opacity=0.85),
    ])
    fig.update_layout(
        barmode="group",
        title=title,
        xaxis_title="Category",
        yaxis_title="Amount (₹)",
        plot_bgcolor="rgba(0,0,0,0)",
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
    )
    st.plotly_chart(fig, width='stretch')


def _render_pie(chart: dict, title: str) -> None:
    """Pie chart from categories and values lists."""
    categories = chart.get("categories", [])
    values = chart.get("values", [])

    if not categories:
        st.info("No data available for pie chart.")
        return

    fig = px.pie(
        names=categories,
        values=values,
        title=title,
        hole=0.35,
        color_discrete_sequence=px.colors.qualitative.Set3,
    )
    fig.update_traces(textposition="inside", textinfo="percent+label")
    st.plotly_chart(fig, width='stretch')


def _render_line_from_data(data: list, title: str) -> None:
    """Line chart from list of {month/label, total_expense}."""
    if not data:
        st.info("No trend data available.")
        return
    df = pd.DataFrame(data)
    x_col = [c for c in df.columns if c != "total_expense"][0]
    fig = px.line(
        df, x=x_col, y="total_expense",
        title=title,
        markers=True,
        labels={x_col: x_col.capitalize(), "total_expense": "Amount (₹)"},
        color_discrete_sequence=["#6C63FF"],
    )
    fig.update_layout(plot_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, width='stretch')
