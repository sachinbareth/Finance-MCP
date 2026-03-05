"""
backend/app/routers/salary.py
------------------------------
Endpoints for setting and retrieving salary.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.database import get_db
from backend.app.dependencies import get_current_user
from backend.app.models import User
from backend.app.schemas import SalaryCreate, SalaryOut
from backend.app.services.budget_service import set_salary, get_salary
from shared.utils import current_month, current_year

router = APIRouter(prefix="/salary", tags=["Salary"])


@router.post("", response_model=SalaryOut)
async def upsert_salary(
    body: SalaryCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Set or update salary for a specific month and year."""
    return await set_salary(db, current_user.id, body)


@router.get("")
async def fetch_salary(
    month: int = current_month(),
    year: int = current_year(),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get salary amount for a specific month/year."""
    amount = await get_salary(db, current_user.id, month, year)
    return {"month": month, "year": year, "salary": amount}
