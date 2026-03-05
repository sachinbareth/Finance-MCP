"""
backend/app/routers/budgets.py
-------------------------------
Endpoints for category budgets.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.database import get_db
from backend.app.dependencies import get_current_user
from backend.app.models import User
from backend.app.schemas import BudgetCreate, BudgetOut, BudgetStatusItem
from backend.app.services.budget_service import set_budget, get_budgets, get_budget_status
from shared.utils import current_month, current_year

router = APIRouter(prefix="/budget", tags=["Budget"])


@router.post("", response_model=BudgetOut)
async def upsert_budget(
    body: BudgetCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create or update a category budget for a month."""
    return await set_budget(db, current_user.id, body)


@router.get("", response_model=list[BudgetOut])
async def list_budgets(
    month: int = current_month(),
    year: int = current_year(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all category budgets for a given month/year."""
    return await get_budgets(db, current_user.id, month, year)


@router.get("/status", response_model=list[BudgetStatusItem])
async def budget_status(
    month: int = current_month(),
    year: int = current_year(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get budget vs actual spending status for all categories."""
    return await get_budget_status(db, current_user.id, month, year)
