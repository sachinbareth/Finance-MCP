"""
backend/app/routers/savings.py
-------------------------------
Endpoints for savings goals and progress.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.database import get_db
from backend.app.dependencies import get_current_user
from backend.app.models import User
from backend.app.schemas import SavingsGoalCreate, SavingsGoalOut, SavingsProgress
from backend.app.services.budget_service import create_savings_goal, list_savings_goals
from backend.app.services.analytics_service import get_savings_progress, get_monthly_savings
from shared.utils import current_month, current_year

router = APIRouter(prefix="/savings", tags=["Savings"])


@router.post("/goal", response_model=SavingsGoalOut)
async def add_savings_goal(
    body: SavingsGoalCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Add a new savings goal."""
    return await create_savings_goal(db, current_user.id, body)


@router.get("/goals", response_model=list[SavingsGoalOut])
async def get_savings_goals(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all savings goals for the current user."""
    return await list_savings_goals(db, current_user.id)


@router.get("/progress", response_model=SavingsProgress)
async def savings_progress(
    month: int = current_month(),
    year: int = current_year(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get savings progress (salary - expenses) for a month."""
    return await get_savings_progress(db, current_user.id, month, year)


@router.get("/monthly")
async def monthly_savings(
    year: int = current_year(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get month-by-month savings for a year."""
    return await get_monthly_savings(db, current_user.id, year)
