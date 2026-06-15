"""
analytics.py
------------
Aggregation and reporting utilities that operate on lists of Transaction
objects already pulled from the database. Keeping these as pure functions
(no DB access inside) makes them trivial to unit test in isolation.
"""

from collections import defaultdict
from datetime import datetime
from typing import Dict, List, Tuple

from pyfinance.models import Category, Transaction, TransactionType


def total_income(transactions: List[Transaction]) -> float:
    return round(sum(t.amount for t in transactions if t.transaction_type == TransactionType.INCOME), 2)


def total_expenses(transactions: List[Transaction]) -> float:
    return round(sum(t.amount for t in transactions if t.transaction_type == TransactionType.EXPENSE), 2)


def net_cash_flow(transactions: List[Transaction]) -> float:
    return round(total_income(transactions) - total_expenses(transactions), 2)


def category_breakdown(transactions: List[Transaction]) -> Dict[str, float]:
    """
    Returns total expense amount per category, sorted descending by amount.
    Income transactions are excluded since this is meant to answer
    'where is my money going?'.
    """
    totals: Dict[str, float] = defaultdict(float)
    for t in transactions:
        if t.transaction_type == TransactionType.EXPENSE:
            key = t.category.value if isinstance(t.category, Category) else t.category
            totals[key] += t.amount

    sorted_totals = dict(
        sorted(totals.items(), key=lambda kv: kv[1], reverse=True)
    )
    return {k: round(v, 2) for k, v in sorted_totals.items()}


def monthly_summary(transactions: List[Transaction], year: int, month: int) -> Dict[str, float]:
    """Filters transactions to a given year/month and summarizes them."""
    prefix = f"{year:04d}-{month:02d}"
    monthly = [t for t in transactions if t.txn_date.startswith(prefix)]

    return {
        "income": total_income(monthly),
        "expenses": total_expenses(monthly),
        "net": net_cash_flow(monthly),
        "transaction_count": len(monthly),
    }


def monthly_trend(transactions: List[Transaction]) -> List[Tuple[str, float, float]]:
    """
    Groups all transactions by calendar month (YYYY-MM) and returns a
    chronologically sorted list of (month, income, expenses) tuples.
    Useful for plotting a cash-flow trend line over time.
    """
    grouped: Dict[str, Dict[str, float]] = defaultdict(lambda: {"income": 0.0, "expenses": 0.0})

    for t in transactions:
        month_key = t.txn_date[:7]  # "YYYY-MM"
        if t.transaction_type == TransactionType.INCOME:
            grouped[month_key]["income"] += t.amount
        elif t.transaction_type == TransactionType.EXPENSE:
            grouped[month_key]["expenses"] += t.amount

    result = [
        (month, round(vals["income"], 2), round(vals["expenses"], 2))
        for month, vals in grouped.items()
    ]
    result.sort(key=lambda row: row[0])
    return result


def average_daily_spend(transactions: List[Transaction]) -> float:
    """Average expense amount per unique day that had at least one expense."""
    expense_dates = {t.txn_date for t in transactions if t.transaction_type == TransactionType.EXPENSE}
    if not expense_dates:
        return 0.0
    return round(total_expenses(transactions) / len(expense_dates), 2)


def top_spending_category(transactions: List[Transaction]) -> Tuple[str, float]:
    """Returns the (category, amount) with the highest total spend, or ('none', 0.0)."""
    breakdown = category_breakdown(transactions)
    if not breakdown:
        return ("none", 0.0)
    top_key = next(iter(breakdown))
    return (top_key, breakdown[top_key])


def budget_status(transactions: List[Transaction], budgets: Dict[str, float]) -> Dict[str, dict]:
    """
    Compares actual spend per category against a budget dict, e.g.
    {"groceries": 400, "entertainment": 100}.

    Returns a dict keyed by category with spent/budget/remaining/over_budget.
    """
    spend = category_breakdown(transactions)
    report = {}
    for category, limit in budgets.items():
        spent = spend.get(category, 0.0)
        report[category] = {
            "spent": round(spent, 2),
            "budget": round(limit, 2),
            "remaining": round(limit - spent, 2),
            "over_budget": spent > limit,
        }
    return report
