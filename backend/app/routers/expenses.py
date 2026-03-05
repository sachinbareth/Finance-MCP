"""
backend/app/routers/expenses.py
--------------------------------
CRUD endpoints for expenses.
"""

from typing import Optional
from datetime import date
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.database import get_db
from backend.app.dependencies import get_current_user
from backend.app.models import User
from backend.app.schemas import ExpenseCreate, ExpenseUpdate, ExpenseOut
from backend.app.services import expense_service

router = APIRouter(prefix="/expenses", tags=["Expenses"])


@router.post("", response_model=ExpenseOut, status_code=status.HTTP_201_CREATED)
async def add_expense(
    body: ExpenseCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Add a new expense for the authenticated user."""
    return await expense_service.create_expense(db, current_user.id, body)


@router.get("", response_model=list[ExpenseOut])
async def get_expenses(
    start_date: str = Query(default=str(date.today().replace(day=1))),
    end_date: str = Query(default=str(date.today())),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List expenses for the current user within a date range."""
    return await expense_service.list_expenses(db, current_user.id, start_date, end_date)


@router.put("/{expense_id}", response_model=ExpenseOut)
async def update_expense(
    expense_id: int,
    body: ExpenseUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Update an existing expense."""
    expense = await expense_service.update_expense(db, current_user.id, expense_id, body)
    if not expense:
        raise HTTPException(status_code=404, detail=f"Expense {expense_id} not found")
    return expense


@router.delete("/{expense_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_expense(
    expense_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete an expense by ID."""
    deleted = await expense_service.delete_expense(db, current_user.id, expense_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Expense {expense_id} not found")
