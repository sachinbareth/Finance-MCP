"""
backend/app/routers/charts.py
------------------------------
Chart data endpoints. Returns structured JSON that Streamlit renders via Plotly.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import date

from backend.app.database import get_db
from backend.app.dependencies import get_current_user
from backend.app.models import User
from backend.app.schemas import ChartData
from backend.app.services import analytics_service
from backend.app.services.budget_service import get_budget_status
from shared.utils import current_month, current_year

router = APIRouter(prefix="/charts", tags=["Charts"])


@router.get("/monthly-spending", response_model=ChartData)
async def monthly_spending_chart(
    year: int = current_year(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Bar chart data: monthly spending for a year."""
    data = await analytics_service.get_monthly_summary(db, current_user.id, year)
    return ChartData(chart_type="bar", title="Monthly Spending", data=data)


@router.get("/category-pie", response_model=ChartData)
async def category_pie_chart(
    start_date: str = Query(default=str(date.today().replace(day=1))),
    end_date: str = Query(default=str(date.today())),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Pie chart data: spending distribution by category."""
    rows = await analytics_service.get_category_spending_report(db, current_user.id, start_date, end_date)
    categories = [r["category"] for r in rows]
    values = [r["total_spent"] for r in rows]
    return ChartData(chart_type="pie", title="Spending by Category", categories=categories, values=values)


@router.get("/expense-trend", response_model=ChartData)
async def expense_trend_chart(
    year: int = current_year(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Line chart data: expense trend over months."""
    data = await analytics_service.get_monthly_summary(db, current_user.id, year)
    return ChartData(chart_type="line", title="Expense Trend", data=data)


@router.get("/budget-vs-spending", response_model=ChartData)
async def budget_vs_spending_chart(
    month: int = current_month(),
    year: int = current_year(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Grouped bar chart data: budget vs actual spending per category."""
    status_list = await get_budget_status(db, current_user.id, month, year)
    categories = [r["category"] for r in status_list]
    budget_vals = [r["budget"] for r in status_list]
    spent_vals = [r["spent"] for r in status_list]
    return ChartData(
        chart_type="bar",
        title="Budget vs Spending",
        categories=categories,
        budget=budget_vals,
        spent=spent_vals,
    )
