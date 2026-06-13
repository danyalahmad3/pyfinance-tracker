"""
database.py
-----------
SQLite persistence layer for PyFinance Tracker.

The Database class wraps all SQL operations so the rest of the
application never has to write raw queries. It uses parameterized
statements throughout to avoid SQL injection, and wraps balance-affecting
operations (transactions) in explicit SQLite transactions so a crash
mid-write can't leave an account balance out of sync with its ledger.
"""

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator, List, Optional

from pyfinance.models import Account, AccountType, Category, Transaction, TransactionType

SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    account_type TEXT NOT NULL,
    balance REAL NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS transactions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id INTEGER NOT NULL,
    amount REAL NOT NULL,
    transaction_type TEXT NOT NULL,
    category TEXT NOT NULL,
    description TEXT DEFAULT '',
    txn_date TEXT NOT NULL,
    FOREIGN KEY (account_id) REFERENCES accounts(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_transactions_account ON transactions(account_id);
CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(txn_date);
CREATE INDEX IF NOT EXISTS idx_transactions_category ON transactions(category);
"""


class AccountNotFoundError(Exception):
    """Raised when an operation references an account id that doesn't exist."""


class Database:
    """Thin, explicit wrapper around the sqlite3 module."""

    def __init__(self, db_path: str = "finance.db") -> None:
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON;")
        self._init_schema()

    def _init_schema(self) -> None:
        self._conn.executescript(SCHEMA)
        self._conn.commit()

    @contextmanager
    def _transaction(self) -> Iterator[sqlite3.Cursor]:
        """Context manager that commits on success and rolls back on error."""
        cur = self._conn.cursor()
        try:
            yield cur
            self._conn.commit()
        except Exception:
            self._conn.rollback()
            raise

    # ------------------------------------------------------------------ #
    # Account operations
    # ------------------------------------------------------------------ #
    def add_account(self, account: Account) -> Account:
        with self._transaction() as cur:
            cur.execute(
                "INSERT INTO accounts (name, account_type, balance, created_at) "
                "VALUES (?, ?, ?, ?)",
                (account.name, account.account_type.value, account.balance, account.created_at),
            )
            account.id = cur.lastrowid
        return account

    def get_account(self, account_id: int) -> Account:
        row = self._conn.execute(
            "SELECT * FROM accounts WHERE id = ?", (account_id,)
        ).fetchone()
        if row is None:
            raise AccountNotFoundError(f"No account with id {account_id}.")
        return self._row_to_account(row)

    def list_accounts(self) -> List[Account]:
        rows = self._conn.execute("SELECT * FROM accounts ORDER BY name").fetchall()
        return [self._row_to_account(r) for r in rows]

    def update_balance(self, account_id: int, new_balance: float) -> None:
        with self._transaction() as cur:
            cur.execute(
                "UPDATE accounts SET balance = ? WHERE id = ?", (new_balance, account_id)
            )
            if cur.rowcount == 0:
                raise AccountNotFoundError(f"No account with id {account_id}.")

    def delete_account(self, account_id: int) -> None:
        with self._transaction() as cur:
            cur.execute("DELETE FROM accounts WHERE id = ?", (account_id,))
            if cur.rowcount == 0:
                raise AccountNotFoundError(f"No account with id {account_id}.")

    @staticmethod
    def _row_to_account(row: sqlite3.Row) -> Account:
        return Account(
            id=row["id"],
            name=row["name"],
            account_type=AccountType(row["account_type"]),
            balance=row["balance"],
            created_at=row["created_at"],
        )

    # ------------------------------------------------------------------ #
    # Transaction operations
    # ------------------------------------------------------------------ #
    def add_transaction(self, txn: Transaction) -> Transaction:
        """
        Inserts a transaction and atomically updates the parent account's
        balance so the two never drift apart.
        """
        account = self.get_account(txn.account_id)  # raises if missing

        if txn.transaction_type == TransactionType.EXPENSE:
            new_balance = account.balance - txn.amount
        else:
            new_balance = account.balance + txn.amount

        with self._transaction() as cur:
            cur.execute(
                "INSERT INTO transactions "
                "(account_id, amount, transaction_type, category, description, txn_date) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (
                    txn.account_id,
                    txn.amount,
                    txn.transaction_type.value,
                    txn.category.value,
                    txn.description,
                    txn.txn_date,
                ),
            )
            txn.id = cur.lastrowid
            cur.execute(
                "UPDATE accounts SET balance = ? WHERE id = ?",
                (new_balance, txn.account_id),
            )
        return txn

    def get_transactions(
        self,
        account_id: Optional[int] = None,
        category: Optional[Category] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> List[Transaction]:
        """Flexible filtered query — every filter is optional and AND-combined."""
        query = "SELECT * FROM transactions WHERE 1=1"
        params: list = []

        if account_id is not None:
            query += " AND account_id = ?"
            params.append(account_id)
        if category is not None:
            query += " AND category = ?"
            params.append(category.value)
        if start_date is not None:
            query += " AND txn_date >= ?"
            params.append(start_date)
        if end_date is not None:
            query += " AND txn_date <= ?"
            params.append(end_date)

        query += " ORDER BY txn_date DESC, id DESC"
        rows = self._conn.execute(query, params).fetchall()
        return [self._row_to_transaction(r) for r in rows]

    def delete_transaction(self, txn_id: int) -> None:
        """Deletes a transaction and reverses its effect on the account balance."""
        row = self._conn.execute(
            "SELECT * FROM transactions WHERE id = ?", (txn_id,)
        ).fetchone()
        if row is None:
            raise ValueError(f"No transaction with id {txn_id}.")

        txn = self._row_to_transaction(row)
        account = self.get_account(txn.account_id)

        if txn.transaction_type == TransactionType.EXPENSE:
            reverted_balance = account.balance + txn.amount
        else:
            reverted_balance = account.balance - txn.amount

        with self._transaction() as cur:
            cur.execute("DELETE FROM transactions WHERE id = ?", (txn_id,))
            cur.execute(
                "UPDATE accounts SET balance = ? WHERE id = ?",
                (reverted_balance, txn.account_id),
            )

    @staticmethod
    def _row_to_transaction(row: sqlite3.Row) -> Transaction:
        return Transaction(
            id=row["id"],
            account_id=row["account_id"],
            amount=row["amount"],
            transaction_type=TransactionType(row["transaction_type"]),
            category=Category(row["category"]),
            description=row["description"] or "",
            txn_date=row["txn_date"],
        )

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "Database":
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
