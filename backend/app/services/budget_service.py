"""
backend/app/services/budget_service.py
----------------------------------------
Async service for salary, category budgets, and savings goals.
"""

from typing import Optional, List
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models import Salary, CategoryBudget, SavingsGoal, Expense
from backend.app.schemas import SalaryCreate, BudgetCreate, SavingsGoalCreate


# ─── Salary ────────────────────────────────────────────────────────────────────

async def set_salary(db: AsyncSession, user_id: int, data: SalaryCreate) -> Salary:
    """Upsert salary for a specific month/year."""
    result = await db.execute(
        select(Salary).where(
            and_(Salary.user_id == user_id, Salary.month == data.month, Salary.year == data.year)
        )
    )
    salary = result.scalar_one_or_none()

    if salary:
        salary.salary_amount = data.amount
    else:
        salary = Salary(user_id=user_id, month=data.month, year=data.year, salary_amount=data.amount)
        db.add(salary)

    await db.commit()
    await db.refresh(salary)
    return salary


async def get_salary(db: AsyncSession, user_id: int, month: int, year: int) -> Optional[float]:
    """Return salary amount for given month/year, or 0.0 if not set."""
    result = await db.execute(
        select(Salary.salary_amount).where(
            and_(Salary.user_id == user_id, Salary.month == month, Salary.year == year)
        )
    )
    row = result.scalar_one_or_none()
    return row if row else 0.0


# ─── Category Budget ───────────────────────────────────────────────────────────

async def set_budget(db: AsyncSession, user_id: int, data: BudgetCreate) -> CategoryBudget:
    """Upsert a category budget for a specific month/year."""
    result = await db.execute(
        select(CategoryBudget).where(
            and_(
                CategoryBudget.user_id == user_id,
                CategoryBudget.category == data.category,
                CategoryBudget.month == data.month,
                CategoryBudget.year == data.year,
            )
        )
    )
    budget = result.scalar_one_or_none()

    if budget:
        budget.budget_amount = data.amount
    else:
        budget = CategoryBudget(
            user_id=user_id,
            category=data.category,
            month=data.month,
            year=data.year,
            budget_amount=data.amount,
        )
        db.add(budget)

    await db.commit()
    await db.refresh(budget)
    return budget


async def get_budgets(db: AsyncSession, user_id: int, month: int, year: int) -> List[CategoryBudget]:
    """Return all category budgets for a given month/year."""
    result = await db.execute(
        select(CategoryBudget).where(
            and_(CategoryBudget.user_id == user_id, CategoryBudget.month == month, CategoryBudget.year == year)
        )
    )
    return result.scalars().all()


async def get_budget_status(db: AsyncSession, user_id: int, month: int, year: int) -> List[dict]:
    """Compare budget vs actual spending per category."""
    budgets_list = await get_budgets(db, user_id, month, year)
    budgets_map = {b.category: b.budget_amount for b in budgets_list}

    # Sum expenses per category for the month
    pattern = f"{year}-{month:02d}-%"
    result = await db.execute(
        select(Expense.category, func.sum(Expense.amount).label("spent"))
        .where(and_(Expense.user_id == user_id, Expense.date.like(pattern)))
        .group_by(Expense.category)
    )
    spending_map = {row.category: row.spent for row in result.all()}

    all_categories = set(budgets_map) | set(spending_map)
    return [
        {
            "category": cat,
            "budget": budgets_map.get(cat, 0.0),
            "spent": spending_map.get(cat, 0.0),
            "remaining": budgets_map.get(cat, 0.0) - spending_map.get(cat, 0.0),
        }
        for cat in sorted(all_categories)
    ]


# ─── Savings Goals ─────────────────────────────────────────────────────────────

async def create_savings_goal(db: AsyncSession, user_id: int, data: SavingsGoalCreate) -> SavingsGoal:
    """Insert a new savings goal for the user."""
    goal = SavingsGoal(
        user_id=user_id,
        goal_name=data.goal_name,
        target_amount=data.target_amount,
        target_date=data.target_date,
    )
    db.add(goal)
    await db.commit()
    await db.refresh(goal)
    return goal


async def list_savings_goals(db: AsyncSession, user_id: int) -> List[SavingsGoal]:
    """Return all savings goals for the user."""
    result = await db.execute(
        select(SavingsGoal).where(SavingsGoal.user_id == user_id)
    )
    return result.scalars().all()
