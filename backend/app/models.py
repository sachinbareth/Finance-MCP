"""
backend/app/models.py
---------------------
SQLAlchemy ORM models — multi-user schema.
Every table includes user_id for data isolation.
"""

from datetime import datetime, date
from sqlalchemy import (
    Integer, String, Float, DateTime, Date,
    ForeignKey, func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.database import Base


# ─── Users ─────────────────────────────────────────────────────────────────────
class User(Base):
    __tablename__ = "users"

    id:              Mapped[int]      = mapped_column(Integer, primary_key=True, index=True)
    email:           Mapped[str]      = mapped_column(String, unique=True, index=True, nullable=False)
    hashed_password: Mapped[str]      = mapped_column(String, nullable=False)
    created_at:      Mapped[datetime] = mapped_column(DateTime, default=func.now())

    # Relationships
    expenses:        Mapped[list["Expense"]]       = relationship("Expense",       back_populates="user", cascade="all, delete-orphan")
    salaries:        Mapped[list["Salary"]]        = relationship("Salary",        back_populates="user", cascade="all, delete-orphan")
    budgets:         Mapped[list["CategoryBudget"]]= relationship("CategoryBudget",back_populates="user", cascade="all, delete-orphan")
    savings_goals:   Mapped[list["SavingsGoal"]]   = relationship("SavingsGoal",   back_populates="user", cascade="all, delete-orphan")
    chat_history:    Mapped[list["ChatHistory"]]   = relationship("ChatHistory",   back_populates="user", cascade="all, delete-orphan")


# ─── Expenses ──────────────────────────────────────────────────────────────────
class Expense(Base):
    __tablename__ = "expenses"

    id:          Mapped[int]   = mapped_column(Integer, primary_key=True, index=True)
    user_id:     Mapped[int]   = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    date:        Mapped[str]   = mapped_column(String, nullable=False)   # ISO format YYYY-MM-DD
    amount:      Mapped[float] = mapped_column(Float, nullable=False)
    category:    Mapped[str]   = mapped_column(String, nullable=False)
    subcategory: Mapped[str]   = mapped_column(String, default="")
    note:        Mapped[str]   = mapped_column(String, default="")
    created_at:  Mapped[datetime] = mapped_column(DateTime, default=func.now())

    user: Mapped["User"] = relationship("User", back_populates="expenses")


# ─── Salary ────────────────────────────────────────────────────────────────────
class Salary(Base):
    __tablename__ = "salary"

    id:            Mapped[int]   = mapped_column(Integer, primary_key=True, index=True)
    user_id:       Mapped[int]   = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    month:         Mapped[int]   = mapped_column(Integer, nullable=False)
    year:          Mapped[int]   = mapped_column(Integer, nullable=False)
    salary_amount: Mapped[float] = mapped_column(Float, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="salaries")


# ─── Category Budget ───────────────────────────────────────────────────────────
class CategoryBudget(Base):
    __tablename__ = "category_budget"

    id:            Mapped[int]   = mapped_column(Integer, primary_key=True, index=True)
    user_id:       Mapped[int]   = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    category:      Mapped[str]   = mapped_column(String, nullable=False)
    month:         Mapped[int]   = mapped_column(Integer, nullable=False)
    year:          Mapped[int]   = mapped_column(Integer, nullable=False)
    budget_amount: Mapped[float] = mapped_column(Float, nullable=False)

    user: Mapped["User"] = relationship("User", back_populates="budgets")


# ─── Savings Goal ──────────────────────────────────────────────────────────────
class SavingsGoal(Base):
    __tablename__ = "savings_goal"

    id:            Mapped[int]   = mapped_column(Integer, primary_key=True, index=True)
    user_id:       Mapped[int]   = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    goal_name:     Mapped[str]   = mapped_column(String, nullable=False)
    target_amount: Mapped[float] = mapped_column(Float, nullable=False)
    target_date:   Mapped[str]   = mapped_column(String, nullable=False)   # ISO format YYYY-MM-DD
    created_at:    Mapped[datetime] = mapped_column(DateTime, default=func.now())

    user: Mapped["User"] = relationship("User", back_populates="savings_goals")


# ─── Chat History ──────────────────────────────────────────────────────────────
class ChatHistory(Base):
    __tablename__ = "chat_history"

    id:          Mapped[int]      = mapped_column(Integer, primary_key=True, index=True)
    user_id:     Mapped[int]      = mapped_column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    role:        Mapped[str]      = mapped_column(String, nullable=False)   # "user" or "assistant"
    content:     Mapped[str]      = mapped_column(String, nullable=False)
    created_at:  Mapped[datetime] = mapped_column(DateTime, default=func.now())

    user: Mapped["User"] = relationship("User", back_populates="chat_history")
