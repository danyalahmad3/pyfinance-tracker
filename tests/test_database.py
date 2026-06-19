"""
test_database.py
-----------------
Unit tests for the Database persistence layer. Each test uses a fresh
temporary SQLite file so tests never interfere with each other or with
any real finance.db on disk.
"""

import os
import tempfile
import unittest

from pyfinance.database import AccountNotFoundError, Database
from pyfinance.models import Account, AccountType, Category, Transaction, TransactionType


class DatabaseTestCase(unittest.TestCase):
    def setUp(self) -> None:
        fd, path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        self.db_path = path
        self.db = Database(self.db_path)

    def tearDown(self) -> None:
        self.db.close()
        os.remove(self.db_path)

    def test_add_and_get_account(self) -> None:
        account = Account(name="Checking", account_type=AccountType.CHECKING, balance=500.0)
        saved = self.db.add_account(account)

        self.assertIsNotNone(saved.id)
        fetched = self.db.get_account(saved.id)
        self.assertEqual(fetched.name, "Checking")
        self.assertEqual(fetched.balance, 500.0)

    def test_get_nonexistent_account_raises(self) -> None:
        with self.assertRaises(AccountNotFoundError):
            self.db.get_account(9999)

    def test_list_accounts_returns_sorted_by_name(self) -> None:
        self.db.add_account(Account(name="Zebra", account_type=AccountType.CASH))
        self.db.add_account(Account(name="Alpha", account_type=AccountType.SAVINGS))

        accounts = self.db.list_accounts()
        names = [a.name for a in accounts]
        self.assertEqual(names, sorted(names))

    def test_add_transaction_updates_balance(self) -> None:
        account = self.db.add_account(
            Account(name="Wallet", account_type=AccountType.CASH, balance=100.0)
        )
        txn = Transaction(
            account_id=account.id,
            amount=30.0,
            transaction_type=TransactionType.EXPENSE,
            category=Category.GROCERIES,
        )
        self.db.add_transaction(txn)

        updated = self.db.get_account(account.id)
        self.assertEqual(updated.balance, 70.0)

    def test_income_transaction_increases_balance(self) -> None:
        account = self.db.add_account(
            Account(name="Wallet", account_type=AccountType.CASH, balance=100.0)
        )
        txn = Transaction(
            account_id=account.id,
            amount=50.0,
            transaction_type=TransactionType.INCOME,
            category=Category.FREELANCE,
        )
        self.db.add_transaction(txn)

        updated = self.db.get_account(account.id)
        self.assertEqual(updated.balance, 150.0)

    def test_add_transaction_with_missing_account_raises(self) -> None:
        txn = Transaction(
            account_id=12345,
            amount=10.0,
            transaction_type=TransactionType.EXPENSE,
            category=Category.OTHER,
        )
        with self.assertRaises(AccountNotFoundError):
            self.db.add_transaction(txn)

    def test_delete_transaction_reverts_balance(self) -> None:
        account = self.db.add_account(
            Account(name="Wallet", account_type=AccountType.CASH, balance=100.0)
        )
        txn = self.db.add_transaction(
            Transaction(
                account_id=account.id,
                amount=40.0,
                transaction_type=TransactionType.EXPENSE,
                category=Category.ENTERTAINMENT,
            )
        )
        self.db.delete_transaction(txn.id)

        reverted = self.db.get_account(account.id)
        self.assertEqual(reverted.balance, 100.0)
        self.assertEqual(self.db.get_transactions(account_id=account.id), [])

    def test_get_transactions_filters_by_category(self) -> None:
        account = self.db.add_account(Account(name="Wallet", account_type=AccountType.CASH, balance=1000))
        self.db.add_transaction(
            Transaction(account_id=account.id, amount=20, transaction_type=TransactionType.EXPENSE,
                        category=Category.GROCERIES)
        )
        self.db.add_transaction(
            Transaction(account_id=account.id, amount=15, transaction_type=TransactionType.EXPENSE,
                        category=Category.TRANSPORT)
        )

        groceries_only = self.db.get_transactions(category=Category.GROCERIES)
        self.assertEqual(len(groceries_only), 1)
        self.assertEqual(groceries_only[0].category, Category.GROCERIES)

    def test_get_transactions_filters_by_date_range(self) -> None:
        account = self.db.add_account(Account(name="Wallet", account_type=AccountType.CASH, balance=1000))
        self.db.add_transaction(
            Transaction(account_id=account.id, amount=10, transaction_type=TransactionType.EXPENSE,
                        category=Category.OTHER, txn_date="2026-01-15")
        )
        self.db.add_transaction(
            Transaction(account_id=account.id, amount=10, transaction_type=TransactionType.EXPENSE,
                        category=Category.OTHER, txn_date="2026-03-15")
        )

        jan_only = self.db.get_transactions(start_date="2026-01-01", end_date="2026-01-31")
        self.assertEqual(len(jan_only), 1)
        self.assertEqual(jan_only[0].txn_date, "2026-01-15")


if __name__ == "__main__":
    unittest.main()
