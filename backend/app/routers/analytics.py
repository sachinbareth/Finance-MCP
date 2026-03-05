"""
backend/app/routers/analytics.py
----------------------------------
Analytics endpoints: summaries, comparisons, alerts.
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.database import get_db
from backend.app.dependencies import get_current_user
from backend.app.models import User
from backend.app.services import analytics_service
from shared.utils import current_month, current_year
from datetime import date

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/monthly-summary")
async def monthly_summary(
    year: int = current_year(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Monthly expense totals for a year."""
    return await analytics_service.get_monthly_summary(db, current_user.id, year)


@router.get("/weekly-summary")
async def weekly_summary(
    year: int = current_year(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Weekly expense totals for a year."""
    return await analytics_service.get_weekly_summary(db, current_user.id, year)


@router.get("/top-categories")
async def top_categories(
    start_date: str = Query(default=str(date.today().replace(day=1))),
    end_date: str = Query(default=str(date.today())),
    limit: int = 5,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Top N spending categories in a date range."""
    return await analytics_service.get_top_categories(db, current_user.id, start_date, end_date, limit)


@router.get("/category-report")
async def category_report(
    start_date: str = Query(default=str(date.today().replace(day=1))),
    end_date: str = Query(default=str(date.today())),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Spending totals for every category in a date range."""
    return await analytics_service.get_category_spending_report(db, current_user.id, start_date, end_date)


@router.get("/compare")
async def compare_months(
    month1: int = Query(...),
    year1: int = Query(...),
    month2: int = Query(...),
    year2: int = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Compare total spending for two months."""
    return await analytics_service.compare_months(db, current_user.id, month1, year1, month2, year2)


@router.get("/alerts")
async def budget_alerts(
    month: int = current_month(),
    year: int = current_year(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Categories where spending exceeds budget."""
    return await analytics_service.check_budget_alerts(db, current_user.id, month, year)


@router.get("/high-spending")
async def high_spending(
    start_date: str = Query(default=str(date.today().replace(day=1))),
    end_date: str = Query(default=str(date.today())),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Categories with above-average spending."""
    return await analytics_service.detect_high_spending(db, current_user.id, start_date, end_date)


@router.get("/advice")
async def financial_advice(
    month: int = current_month(),
    year: int = current_year(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Rule-based financial advice for the current month."""
    return await analytics_service.get_ai_advice(db, current_user.id, month, year)
