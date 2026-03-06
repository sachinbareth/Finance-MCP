"""
backend/app/services/analytics_service.py
-------------------------------------------
Async analytics and chart aggregation queries.
"""

from typing import List, Dict, Any
from sqlalchemy import text, select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.models import Expense, Salary, CategoryBudget


MONTH_NAMES = {
    "01": "Jan", "02": "Feb", "03": "Mar", "04": "Apr",
    "05": "May", "06": "Jun", "07": "Jul", "08": "Aug",
    "09": "Sep", "10": "Oct", "11": "Nov", "12": "Dec",
}


async def get_monthly_summary(db: AsyncSession, user_id: int, year: int) -> List[Dict]:
    """Monthly total expenses for a year."""
    stmt = text("""
        SELECT EXTRACT(MONTH FROM CAST(date AS DATE)) AS month, SUM(amount) AS total_expense
        FROM expenses WHERE user_id = :uid AND EXTRACT(YEAR FROM CAST(date AS DATE)) = :yr
        GROUP BY month ORDER BY month ASC
    """)
    result = await db.execute(stmt, {"uid": user_id, "yr": str(year)})
    return [{"month": MONTH_NAMES.get(r.month, r.month), "total_expense": r.total_expense}
            for r in result.all()]


async def get_weekly_summary(db: AsyncSession, user_id: int, year: int) -> List[Dict]:
    """Weekly total expenses for a year."""
    stmt = text("""
        SELECT EXTRACT(WEEK FROM CAST(date AS DATE)) AS week, SUM(amount) AS total_expense
        FROM expenses WHERE user_id = :uid AND EXTRACT(YEAR FROM CAST(date AS DATE)) = :yr
        GROUP BY week ORDER BY week ASC
    """)
    result = await db.execute(stmt, {"uid": user_id, "yr": str(year)})
    return [{"week": r.week, "total_expense": r.total_expense} for r in result.all()]


async def get_top_categories(
    db: AsyncSession, user_id: int, start_date: str, end_date: str, limit: int = 5
) -> List[Dict]:
    """Top N categories by total spend in a date range."""
    stmt = text("""
        SELECT category, SUM(amount) AS total_spent
        FROM expenses
        WHERE user_id = :uid AND date BETWEEN :s AND :e
        GROUP BY category ORDER BY total_spent DESC LIMIT :lim
    """)
    result = await db.execute(stmt, {"uid": user_id, "s": start_date, "e": end_date, "lim": limit})
    return [{"category": r.category, "total_spent": r.total_spent} for r in result.all()]


async def get_category_spending_report(
    db: AsyncSession, user_id: int, start_date: str, end_date: str
) -> List[Dict]:
    """All categories and their totals in a date range."""
    stmt = text("""
        SELECT category, SUM(amount) AS total_spent
        FROM expenses
        WHERE user_id = :uid AND date BETWEEN :s AND :e
        GROUP BY category ORDER BY category ASC
    """)
    result = await db.execute(stmt, {"uid": user_id, "s": start_date, "e": end_date})
    return [{"category": r.category, "total_spent": r.total_spent} for r in result.all()]


async def compare_months(
    db: AsyncSession, user_id: int,
    month1: int, year1: int, month2: int, year2: int
) -> Dict:
    """Side-by-side comparison of two months."""
    async def month_total(m: int, y: int) -> float:
        pattern = f"{y}-{m:02d}-%"
        stmt = text("SELECT SUM(amount) FROM expenses WHERE user_id=:uid AND date LIKE :p")
        result = await db.execute(stmt, {"uid": user_id, "p": pattern})
        val = result.scalar()
        return val or 0.0

    m1 = await month_total(month1, year1)
    m2 = await month_total(month2, year2)
    return {"month1_total": m1, "month2_total": m2, "difference": abs(m1 - m2)}


async def check_budget_alerts(db: AsyncSession, user_id: int, month: int, year: int) -> List[Dict]:
    """Return categories where spending exceeds budget."""
    pattern = f"{year}-{month:02d}-%"

    result = await db.execute(
        select(CategoryBudget.category, CategoryBudget.budget_amount)
        .where(and_(CategoryBudget.user_id == user_id, CategoryBudget.month == month, CategoryBudget.year == year))
    )
    budgets = {r.category: r.budget_amount for r in result.all()}

    stmt = text("""
        SELECT category, SUM(amount) AS spent FROM expenses
        WHERE user_id=:uid AND date LIKE :p GROUP BY category
    """)
    result = await db.execute(stmt, {"uid": user_id, "p": pattern})
    spending = {r.category: r.spent for r in result.all()}

    return [
        {"category": cat, "budget": budget, "spent": spending.get(cat, 0.0), "alert": "Budget exceeded"}
        for cat, budget in budgets.items()
        if spending.get(cat, 0.0) > budget
    ]


async def detect_high_spending(
    db: AsyncSession, user_id: int, start_date: str, end_date: str
) -> List[Dict]:
    """Flag categories spending above average."""
    stmt = text("""
        SELECT category, SUM(amount) AS spent FROM expenses
        WHERE user_id=:uid AND date BETWEEN :s AND :e GROUP BY category
    """)
    result = await db.execute(stmt, {"uid": user_id, "s": start_date, "e": end_date})
    rows = result.all()
    if not rows:
        return []
    avg = sum(r.spent for r in rows) / len(rows)
    return [
        {"category": r.category, "spent": r.spent, "avg_spending": round(avg, 2), "alert": "High spending"}
        for r in rows if r.spent > avg
    ]


async def get_savings_progress(db: AsyncSession, user_id: int, month: int, year: int) -> Dict:
    """Calculate savings for a month = salary - expenses."""
    sal_result = await db.execute(
        select(Salary.salary_amount)
        .where(and_(Salary.user_id == user_id, Salary.month == month, Salary.year == year))
    )
    salary = float(sal_result.scalar_one_or_none() or 0.0)

    pattern = f"{year}-{month:02d}-%"
    stmt = text("SELECT SUM(amount) FROM expenses WHERE user_id=:uid AND date LIKE :p")
    exp_result = await db.execute(stmt, {"uid": user_id, "p": pattern})
    expenses = float(exp_result.scalar() or 0.0)

    return {"month": month, "year": year, "salary": salary, "expenses": expenses, "saved": salary - expenses}


async def get_monthly_savings(db: AsyncSession, user_id: int, year: int) -> List[Dict]:
    """Month-by-month savings for a year."""
    sal_result = await db.execute(
        select(Salary.month, Salary.salary_amount)
        .where(and_(Salary.user_id == user_id, Salary.year == year))
    )
    salaries = {int(r.month): float(r.salary_amount) for r in sal_result.all()}

    stmt = text("""
        SELECT EXTRACT(MONTH FROM CAST(date AS DATE)) AS month, SUM(amount) AS total
        FROM expenses WHERE user_id=:uid AND EXTRACT(YEAR FROM CAST(date AS DATE))=:yr GROUP BY month
    """)
    exp_result = await db.execute(stmt, {"uid": user_id, "yr": str(year)})
    expenses = {int(r.month): float(r.total) if r.total else 0.0 for r in exp_result.all()}

    all_months = sorted(set(salaries) | set(expenses))
    return [{"month": m, "saved": salaries.get(m, 0.0) - expenses.get(m, 0.0)} for m in all_months]


async def get_ai_advice(db: AsyncSession, user_id: int, month: int, year: int) -> Dict:
    """Rule-based AI financial advice for a month."""
    progress = await get_savings_progress(db, user_id, month, year)
    salary, expenses = progress["salary"], progress["expenses"]
    remaining = salary - expenses

    top_cat_stmt = text("""
        SELECT category, SUM(amount) AS spent FROM expenses
        WHERE user_id=:uid AND date LIKE :p
        GROUP BY category ORDER BY spent DESC LIMIT 1
    """)
    result = await db.execute(top_cat_stmt, {"uid": user_id, "p": f"{year}-{month:02d}-%"})
    row = result.first()
    top_category = row.category if row else None
    top_spent = row.spent if row else 0.0

    advice = []
    if salary > 0:
        if expenses > 0.8 * salary:
            advice.append("Your spending is quite high (>80% of income). Try to cut non-essential expenses.")
        savings_pct = (remaining / salary) * 100
        if savings_pct < 10:
            advice.append("Try increasing your savings to at least 20% of your salary.")
        elif savings_pct >= 20:
            advice.append(f"Great! You are saving {savings_pct:.0f}% of your income — keep it up!")
        else:
            advice.append("You are saving, but try to push towards 20% or more for better financial health.")
    else:
        advice.append("No salary recorded for this month. Add your salary to get personalized advice.")

    if top_category:
        advice.append(f"Your highest spending category is '{top_category}' (₹{top_spent:,.2f}). Review if it can be reduced.")

    return {
        "salary": salary,
        "expenses": expenses,
        "remaining": remaining,
        "top_spending_category": top_category or "None",
        "advice": advice,
    }
