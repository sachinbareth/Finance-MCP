"""
backend/app/mcp_tools/mcp_server.py
--------------------------------------
FastMCP server that exposes the same tools as the original main.py,
but wired to the async multi-user database.
This can be run standalone: `python -m backend.app.mcp_tools.mcp_server`
or mounted inside FastAPI as a sub-application.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../../../.."))

from fastmcp import FastMCP
from backend.app.database import AsyncSessionLocal
from backend.app.services import expense_service, analytics_service
from backend.app.services.budget_service import (
    set_salary as _set_salary,
    set_budget as _set_budget,
    get_budget_status as _get_budget_status,
    create_savings_goal as _create_savings_goal,
    list_savings_goals as _list_savings_goals,
)
from backend.app.schemas import (
    ExpenseCreate, ExpenseUpdate, SalaryCreate, BudgetCreate, SavingsGoalCreate
)
from shared.utils import current_month, current_year

mcp = FastMCP(name="ExpenseTrackerMCP")


def _session():
    """Helper to get an async session context."""
    return AsyncSessionLocal()


# ─── Expense Tools ─────────────────────────────────────────────────────────────

@mcp.tool()
async def add_expense(user_id: int, date: str, amount: float, category: str,
                      subcategory: str = "", note: str = "") -> dict:
    """Add a new expense for a user."""
    async with _session() as db:
        exp = await expense_service.create_expense(
            db, user_id,
            ExpenseCreate(date=date, amount=amount, category=category,
                          subcategory=subcategory, note=note)
        )
        return {"status": "ok", "id": exp.id}


@mcp.tool()
async def list_expenses(user_id: int, start_date: str, end_date: str) -> list:
    """List expenses for a user in a date range."""
    async with _session() as db:
        rows = await expense_service.list_expenses(db, user_id, start_date, end_date)
        return [{"id": r.id, "date": r.date, "amount": r.amount,
                 "category": r.category, "note": r.note} for r in rows]


@mcp.tool()
async def delete_expense(user_id: int, expense_id: int) -> dict:
    """Delete an expense by ID."""
    async with _session() as db:
        ok = await expense_service.delete_expense(db, user_id, expense_id)
        return {"status": "ok" if ok else "not_found"}


# ─── Salary Tools ──────────────────────────────────────────────────────────────

@mcp.tool()
async def set_salary(user_id: int, month: int, year: int, amount: float) -> dict:
    """Set or update salary for a user."""
    async with _session() as db:
        s = await _set_salary(db, user_id, SalaryCreate(month=month, year=year, amount=amount))
        return {"status": "ok", "salary": s.salary_amount}


# ─── Budget Tools ──────────────────────────────────────────────────────────────

@mcp.tool()
async def set_category_budget(user_id: int, category: str, month: int,
                               year: int, amount: float) -> dict:
    """Set a category budget for a user."""
    async with _session() as db:
        b = await _set_budget(db, user_id, BudgetCreate(category=category, month=month,
                                                         year=year, amount=amount))
        return {"status": "ok", "budget": b.budget_amount}


@mcp.tool()
async def get_category_budget_status(user_id: int, month: int, year: int) -> list:
    """Get budget vs spending status for all categories."""
    async with _session() as db:
        return await _get_budget_status(db, user_id, month, year)


# ─── Analytics Tools ───────────────────────────────────────────────────────────

@mcp.tool()
async def get_monthly_summary(user_id: int, year: int) -> list:
    """Monthly expense totals for a year."""
    async with _session() as db:
        return await analytics_service.get_monthly_summary(db, user_id, year)


@mcp.tool()
async def get_top_categories(user_id: int, start_date: str, end_date: str, limit: int = 5) -> list:
    """Top spending categories in a date range."""
    async with _session() as db:
        return await analytics_service.get_top_categories(db, user_id, start_date, end_date, limit)


@mcp.tool()
async def get_savings_progress(user_id: int, month: int, year: int) -> dict:
    """Calculate savings for a month."""
    async with _session() as db:
        return await analytics_service.get_savings_progress(db, user_id, month, year)


@mcp.tool()
async def get_financial_advice(user_id: int, month: int, year: int) -> dict:
    """AI-based financial advice for a month."""
    async with _session() as db:
        return await analytics_service.get_ai_advice(db, user_id, month, year)


@mcp.tool()
async def check_budget_alerts(user_id: int, month: int, year: int) -> list:
    """Check which categories exceeded their budget."""
    async with _session() as db:
        return await analytics_service.check_budget_alerts(db, user_id, month, year)


# ─── Savings Goal Tools ────────────────────────────────────────────────────────

@mcp.tool()
async def set_savings_goal(user_id: int, goal_name: str,
                            target_amount: float, target_date: str) -> dict:
    """Create a new savings goal."""
    async with _session() as db:
        g = await _create_savings_goal(
            db, user_id,
            SavingsGoalCreate(goal_name=goal_name, target_amount=target_amount, target_date=target_date)
        )
        return {"status": "ok", "goal_id": g.id}


if __name__ == "__main__":
    mcp.run()
