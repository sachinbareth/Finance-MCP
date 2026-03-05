"""
backend/app/schemas.py
----------------------
Pydantic v2 schemas for request bodies and response models.
"""

from __future__ import annotations
from datetime import datetime
from typing import Optional, List, Any
from pydantic import BaseModel, EmailStr, field_validator


# ══════════════════════════════════════════════════════════════════════════════
# AUTH
# ══════════════════════════════════════════════════════════════════════════════

class UserRegister(BaseModel):
    email: EmailStr
    password: str


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    email: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ══════════════════════════════════════════════════════════════════════════════
# EXPENSES
# ══════════════════════════════════════════════════════════════════════════════

class ExpenseCreate(BaseModel):
    date: str                        # YYYY-MM-DD
    amount: float
    category: str
    subcategory: Optional[str] = ""
    note: Optional[str] = ""

    @field_validator("amount")
    @classmethod
    def amount_positive(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("Amount must be positive")
        return v


class ExpenseUpdate(BaseModel):
    date: Optional[str] = None
    amount: Optional[float] = None
    category: Optional[str] = None
    subcategory: Optional[str] = None
    note: Optional[str] = None


class ExpenseOut(BaseModel):
    id: int
    user_id: int
    date: str
    amount: float
    category: str
    subcategory: str
    note: str
    created_at: datetime

    model_config = {"from_attributes": True}


# ══════════════════════════════════════════════════════════════════════════════
# SALARY
# ══════════════════════════════════════════════════════════════════════════════

class SalaryCreate(BaseModel):
    month: int
    year: int
    amount: float

    @field_validator("month")
    @classmethod
    def valid_month(cls, v: int) -> int:
        if not (1 <= v <= 12):
            raise ValueError("Month must be between 1 and 12")
        return v


class SalaryOut(BaseModel):
    id: int
    month: int
    year: int
    salary_amount: float

    model_config = {"from_attributes": True}


# ══════════════════════════════════════════════════════════════════════════════
# BUDGET
# ══════════════════════════════════════════════════════════════════════════════

class BudgetCreate(BaseModel):
    category: str
    month: int
    year: int
    amount: float


class BudgetOut(BaseModel):
    id: int
    category: str
    month: int
    year: int
    budget_amount: float

    model_config = {"from_attributes": True}


class BudgetStatusItem(BaseModel):
    category: str
    budget: float
    spent: float
    remaining: float


# ══════════════════════════════════════════════════════════════════════════════
# SAVINGS
# ══════════════════════════════════════════════════════════════════════════════

class SavingsGoalCreate(BaseModel):
    goal_name: str
    target_amount: float
    target_date: str          # YYYY-MM-DD


class SavingsGoalOut(BaseModel):
    id: int
    goal_name: str
    target_amount: float
    target_date: str
    created_at: datetime

    model_config = {"from_attributes": True}


class SavingsProgress(BaseModel):
    month: int
    year: int
    salary: float
    expenses: float
    saved: float


# ══════════════════════════════════════════════════════════════════════════════
# ANALYTICS
# ══════════════════════════════════════════════════════════════════════════════

class CategorySpend(BaseModel):
    category: str
    total_spent: float


class MonthlySummary(BaseModel):
    month: str
    total_expense: float


class WeeklySummary(BaseModel):
    week: int
    total_expense: float


class MonthComparison(BaseModel):
    month1_total: float
    month2_total: float
    difference: float


class BudgetAlert(BaseModel):
    category: str
    budget: float
    spent: float
    alert: str


# ══════════════════════════════════════════════════════════════════════════════
# CHARTS
# ══════════════════════════════════════════════════════════════════════════════

class ChartData(BaseModel):
    chart_type: str
    title: Optional[str] = None
    data: Optional[List[Any]] = None
    categories: Optional[List[str]] = None
    values: Optional[List[float]] = None
    budget: Optional[List[float]] = None
    spent: Optional[List[float]] = None


# ══════════════════════════════════════════════════════════════════════════════
# AI CHAT
# ══════════════════════════════════════════════════════════════════════════════

class ChatMessage(BaseModel):
    message: str


class ChatResponse(BaseModel):
    reply: str
    chart: Optional[ChartData] = None
    data: Optional[Any] = None
