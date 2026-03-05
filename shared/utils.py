"""
shared/utils.py
---------------
Utility helpers shared between backend and frontend.
"""

from datetime import date, datetime


def today_str() -> str:
    """Return today's date as YYYY-MM-DD string."""
    return date.today().isoformat()


def month_year_pattern(month: int, year: int) -> str:
    """Return a LIKE pattern for date filtering: e.g. '2026-03-%'"""
    return f"{year}-{month:02d}-%"


def month_name(month_num: int) -> str:
    """Convert integer month to abbreviated name."""
    names = {
        1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr",
        5: "May", 6: "Jun", 7: "Jul", 8: "Aug",
        9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec",
    }
    return names.get(month_num, str(month_num))


def current_month() -> int:
    return datetime.now().month


def current_year() -> int:
    return datetime.now().year


def format_currency(amount: float, symbol: str = "₹") -> str:
    """Format a float as a currency string."""
    return f"{symbol}{amount:,.2f}"
