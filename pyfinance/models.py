"""
models.py
---------
Defines the core data structures used throughout PyFinance Tracker.

Using dataclasses keeps the models lightweight, type-checked, and easy
to serialize for export (CSV/JSON) without pulling in external
dependencies like Pydantic.
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import Optional


class AccountType(str, Enum):
    CHECKING = "checking"
    SAVINGS = "savings"
    CREDIT = "credit"
    CASH = "cash"
    INVESTMENT = "investment"


class TransactionType(str, Enum):
    INCOME = "income"
    EXPENSE = "expense"
    TRANSFER = "transfer"


class Category(str, Enum):
    SALARY = "salary"
    FREELANCE = "freelance"
    GROCERIES = "groceries"
    RENT = "rent"
    UTILITIES = "utilities"
    TRANSPORT = "transport"
    ENTERTAINMENT = "entertainment"
    HEALTHCARE = "healthcare"
    EDUCATION = "education"
    SAVINGS_GOAL = "savings_goal"
    OTHER = "other"


@dataclass
class Account:
    """Represents a single financial account (bank, cash, card, etc.)."""

    name: str
    account_type: AccountType
    balance: float = 0.0
    id: Optional[int] = None
    created_at: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))

    def deposit(self, amount: float) -> None:
        if amount <= 0:
            raise ValueError("Deposit amount must be positive.")
        self.balance += amount

    def withdraw(self, amount: float) -> None:
        if amount <= 0:
            raise ValueError("Withdrawal amount must be positive.")
        if amount > self.balance and self.account_type != AccountType.CREDIT:
            raise ValueError(
                f"Insufficient funds in '{self.name}': "
                f"balance is {self.balance:.2f}, attempted withdrawal {amount:.2f}."
            )
        self.balance -= amount

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "account_type": self.account_type.value
            if isinstance(self.account_type, AccountType)
            else self.account_type,
            "balance": round(self.balance, 2),
            "created_at": self.created_at,
        }


@dataclass
class Transaction:
    """Represents a single financial transaction tied to an account."""

    account_id: int
    amount: float
    transaction_type: TransactionType
    category: Category
    description: str = ""
    txn_date: str = field(default_factory=lambda: date.today().isoformat())
    id: Optional[int] = None

    def __post_init__(self) -> None:
        if self.amount <= 0:
            raise ValueError("Transaction amount must be a positive number.")
        try:
            datetime.strptime(self.txn_date, "%Y-%m-%d")
        except ValueError as exc:
            raise ValueError(
                f"txn_date must be in YYYY-MM-DD format, got '{self.txn_date}'."
            ) from exc

    @property
    def signed_amount(self) -> float:
        """Returns amount as negative for expenses, positive for income."""
        if self.transaction_type == TransactionType.EXPENSE:
            return -abs(self.amount)
        return abs(self.amount)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "account_id": self.account_id,
            "amount": round(self.amount, 2),
            "transaction_type": self.transaction_type.value
            if isinstance(self.transaction_type, TransactionType)
            else self.transaction_type,
            "category": self.category.value
            if isinstance(self.category, Category)
            else self.category,
            "description": self.description,
            "txn_date": self.txn_date,
        }
