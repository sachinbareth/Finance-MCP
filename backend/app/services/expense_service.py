"""
backend/app/services/expense_service.py
----------------------------------------
Async CRUD service for expenses, all queries filtered by user_id.
"""

from typing import Optional, List
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models import Expense
from backend.app.schemas import ExpenseCreate, ExpenseUpdate


async def create_expense(db: AsyncSession, user_id: int, data: ExpenseCreate) -> Expense:
    """Insert a new expense record for the given user."""
    expense = Expense(
        user_id=user_id,
        date=data.date,
        amount=data.amount,
        category=data.category,
        subcategory=data.subcategory or "",
        note=data.note or "",
    )
    db.add(expense)
    await db.commit()
    await db.refresh(expense)
    return expense


async def list_expenses(
    db: AsyncSession,
    user_id: int,
    start_date: str,
    end_date: str,
) -> List[Expense]:
    """Return all expenses for a user within an inclusive date range."""
    result = await db.execute(
        select(Expense)
        .where(
            and_(
                Expense.user_id == user_id,
                Expense.date >= start_date,
                Expense.date <= end_date,
            )
        )
        .order_by(Expense.date.asc())
    )
    return result.scalars().all()


async def get_expense(db: AsyncSession, user_id: int, expense_id: int) -> Optional[Expense]:
    """Fetch a single expense by ID, ensuring it belongs to the user."""
    result = await db.execute(
        select(Expense).where(
            and_(Expense.id == expense_id, Expense.user_id == user_id)
        )
    )
    return result.scalar_one_or_none()


async def update_expense(
    db: AsyncSession, user_id: int, expense_id: int, data: ExpenseUpdate
) -> Optional[Expense]:
    """Update fields on an existing expense. Returns None if not found."""
    expense = await get_expense(db, user_id, expense_id)
    if not expense:
        return None

    if data.date is not None:       expense.date        = data.date
    if data.amount is not None:     expense.amount      = data.amount
    if data.category is not None:   expense.category    = data.category
    if data.subcategory is not None:expense.subcategory = data.subcategory
    if data.note is not None:       expense.note        = data.note

    await db.commit()
    await db.refresh(expense)
    return expense


async def delete_expense(db: AsyncSession, user_id: int, expense_id: int) -> bool:
    """Delete an expense. Returns True if deleted, False if not found."""
    expense = await get_expense(db, user_id, expense_id)
    if not expense:
        return False
    await db.delete(expense)
    await db.commit()
    return True
