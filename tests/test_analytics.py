"""
test_analytics.py
------------------
Unit tests for the pure aggregation functions in analytics.py.
These don't touch the database at all — just lists of Transaction objects.
"""

import unittest

from pyfinance.analytics import (
    average_daily_spend,
    budget_status,
    category_breakdown,
    monthly_summary,
    monthly_trend,
    net_cash_flow,
    top_spending_category,
    total_expenses,
    total_income,
)
from pyfinance.models import Category, Transaction, TransactionType


def make_txn(amount, ttype, category, txn_date="2026-01-01", account_id=1):
    return Transaction(
        account_id=account_id,
        amount=amount,
        transaction_type=ttype,
        category=category,
        txn_date=txn_date,
    )


class AnalyticsTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.transactions = [
            make_txn(2000, TransactionType.INCOME, Category.SALARY, "2026-01-01"),
            make_txn(300, TransactionType.EXPENSE, Category.RENT, "2026-01-02"),
            make_txn(150, TransactionType.EXPENSE, Category.GROCERIES, "2026-01-05"),
            make_txn(50, TransactionType.EXPENSE, Category.GROCERIES, "2026-01-10"),
            make_txn(500, TransactionType.INCOME, Category.FREELANCE, "2026-02-01"),
            make_txn(100, TransactionType.EXPENSE, Category.ENTERTAINMENT, "2026-02-05"),
        ]

    def test_total_income(self) -> None:
        self.assertEqual(total_income(self.transactions), 2500.0)

    def test_total_expenses(self) -> None:
        self.assertEqual(total_expenses(self.transactions), 600.0)

    def test_net_cash_flow(self) -> None:
        self.assertEqual(net_cash_flow(self.transactions), 1900.0)

    def test_category_breakdown_sorted_descending(self) -> None:
        breakdown = category_breakdown(self.transactions)
        keys = list(breakdown.keys())
        values = list(breakdown.values())
        self.assertEqual(values, sorted(values, reverse=True))
        self.assertEqual(breakdown["groceries"], 200.0)
        self.assertEqual(breakdown["rent"], 300.0)

    def test_monthly_summary(self) -> None:
        summary = monthly_summary(self.transactions, 2026, 1)
        self.assertEqual(summary["income"], 2000.0)
        self.assertEqual(summary["expenses"], 500.0)
        self.assertEqual(summary["net"], 1500.0)
        self.assertEqual(summary["transaction_count"], 4)

    def test_monthly_summary_for_empty_month(self) -> None:
        summary = monthly_summary(self.transactions, 2026, 6)
        self.assertEqual(summary["transaction_count"], 0)
        self.assertEqual(summary["net"], 0.0)

    def test_monthly_trend_is_chronological(self) -> None:
        trend = monthly_trend(self.transactions)
        months = [row[0] for row in trend]
        self.assertEqual(months, sorted(months))
        self.assertEqual(trend[0], ("2026-01", 2000.0, 500.0))
        self.assertEqual(trend[1], ("2026-02", 500.0, 100.0))

    def test_average_daily_spend(self) -> None:
        # 3 distinct expense days in January: 01-02, 01-05, 01-10, plus 02-05 -> 4 days, 600 total
        result = average_daily_spend(self.transactions)
        self.assertEqual(result, 150.0)

    def test_average_daily_spend_with_no_expenses(self) -> None:
        income_only = [make_txn(100, TransactionType.INCOME, Category.SALARY)]
        self.assertEqual(average_daily_spend(income_only), 0.0)

    def test_top_spending_category(self) -> None:
        category, amount = top_spending_category(self.transactions)
        self.assertEqual(category, "rent")
        self.assertEqual(amount, 300.0)

    def test_top_spending_category_with_no_data(self) -> None:
        category, amount = top_spending_category([])
        self.assertEqual(category, "none")
        self.assertEqual(amount, 0.0)

    def test_budget_status_flags_overspend(self) -> None:
        budgets = {"groceries": 100.0, "rent": 500.0}
        status = budget_status(self.transactions, budgets)

        self.assertTrue(status["groceries"]["over_budget"])
        self.assertEqual(status["groceries"]["remaining"], -100.0)
        self.assertFalse(status["rent"]["over_budget"])
        self.assertEqual(status["rent"]["remaining"], 200.0)


if __name__ == "__main__":
    unittest.main()
