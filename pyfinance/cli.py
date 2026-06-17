"""
cli.py
------
Command line interface for PyFinance Tracker, built entirely on argparse
(no third-party CLI frameworks required).

Run `python main.py --help` to see all available commands.
"""

import argparse
import csv
import json
import sys
from typing import List, Optional

from pyfinance.analytics import (
    category_breakdown,
    monthly_summary,
    monthly_trend,
    net_cash_flow,
    total_expenses,
    total_income,
)
from pyfinance.database import AccountNotFoundError, Database
from pyfinance.models import Account, AccountType, Category, Transaction, TransactionType


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pyfinance",
        description="A simple, file-based personal finance tracker.",
    )
    parser.add_argument(
        "--db",
        default="finance.db",
        help="Path to the SQLite database file (default: finance.db)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # --- add-account ---
    p_acc = sub.add_parser("add-account", help="Create a new account")
    p_acc.add_argument("name", help="Account name, e.g. 'Main Checking'")
    p_acc.add_argument(
        "--type",
        dest="account_type",
        choices=[t.value for t in AccountType],
        default=AccountType.CHECKING.value,
    )
    p_acc.add_argument("--balance", type=float, default=0.0, help="Starting balance")

    # --- list-accounts ---
    sub.add_parser("list-accounts", help="List all accounts and balances")

    # --- add-transaction ---
    p_txn = sub.add_parser("add-transaction", help="Record a new transaction")
    p_txn.add_argument("account_id", type=int)
    p_txn.add_argument("amount", type=float)
    p_txn.add_argument(
        "--type",
        dest="txn_type",
        choices=[t.value for t in TransactionType],
        required=True,
    )
    p_txn.add_argument(
        "--category",
        choices=[c.value for c in Category],
        default=Category.OTHER.value,
    )
    p_txn.add_argument("--description", default="")
    p_txn.add_argument("--date", dest="txn_date", help="YYYY-MM-DD, defaults to today")

    # --- list-transactions ---
    p_list = sub.add_parser("list-transactions", help="List transactions with optional filters")
    p_list.add_argument("--account-id", type=int)
    p_list.add_argument("--category", choices=[c.value for c in Category])
    p_list.add_argument("--start-date")
    p_list.add_argument("--end-date")

    # --- delete-transaction ---
    p_del = sub.add_parser("delete-transaction", help="Delete a transaction by id")
    p_del.add_argument("transaction_id", type=int)

    # --- report ---
    p_report = sub.add_parser("report", help="Show financial summaries")
    p_report.add_argument(
        "--type",
        dest="report_type",
        choices=["summary", "category", "trend", "monthly"],
        default="summary",
    )
    p_report.add_argument("--year", type=int)
    p_report.add_argument("--month", type=int)

    # --- export ---
    p_export = sub.add_parser("export", help="Export transactions to CSV or JSON")
    p_export.add_argument("output_path")
    p_export.add_argument("--format", choices=["csv", "json"], default="csv")

    return parser


def cmd_add_account(db: Database, args: argparse.Namespace) -> None:
    account = Account(
        name=args.name,
        account_type=AccountType(args.account_type),
        balance=args.balance,
    )
    saved = db.add_account(account)
    print(f"Created account #{saved.id} '{saved.name}' ({saved.account_type.value}) "
          f"with balance {saved.balance:.2f}")


def cmd_list_accounts(db: Database, _: argparse.Namespace) -> None:
    accounts = db.list_accounts()
    if not accounts:
        print("No accounts yet. Create one with 'add-account'.")
        return
    print(f"{'ID':<4} {'Name':<20} {'Type':<12} {'Balance':>12}")
    print("-" * 50)
    for acc in accounts:
        print(f"{acc.id:<4} {acc.name:<20} {acc.account_type.value:<12} {acc.balance:>12.2f}")


def cmd_add_transaction(db: Database, args: argparse.Namespace) -> None:
    kwargs = dict(
        account_id=args.account_id,
        amount=args.amount,
        transaction_type=TransactionType(args.txn_type),
        category=Category(args.category),
        description=args.description,
    )
    if args.txn_date:
        kwargs["txn_date"] = args.txn_date

    try:
        txn = Transaction(**kwargs)
        saved = db.add_transaction(txn)
        print(f"Recorded transaction #{saved.id}: {saved.transaction_type.value} of "
              f"{saved.amount:.2f} ({saved.category.value}) on {saved.txn_date}")
    except (ValueError, AccountNotFoundError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


def cmd_list_transactions(db: Database, args: argparse.Namespace) -> None:
    category = Category(args.category) if args.category else None
    txns = db.get_transactions(
        account_id=args.account_id,
        category=category,
        start_date=args.start_date,
        end_date=args.end_date,
    )
    if not txns:
        print("No transactions found for the given filters.")
        return

    print(f"{'ID':<5} {'Date':<12} {'Type':<10} {'Category':<14} {'Amount':>10}  Description")
    print("-" * 75)
    for t in txns:
        print(
            f"{t.id:<5} {t.txn_date:<12} {t.transaction_type.value:<10} "
            f"{t.category.value:<14} {t.amount:>10.2f}  {t.description}"
        )


def cmd_delete_transaction(db: Database, args: argparse.Namespace) -> None:
    try:
        db.delete_transaction(args.transaction_id)
        print(f"Deleted transaction #{args.transaction_id} and reverted its balance effect.")
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)


def cmd_report(db: Database, args: argparse.Namespace) -> None:
    txns = db.get_transactions()

    if args.report_type == "summary":
        print(f"Total income:   {total_income(txns):>12.2f}")
        print(f"Total expenses:  {total_expenses(txns):>12.2f}")
        print(f"Net cash flow:  {net_cash_flow(txns):>12.2f}")

    elif args.report_type == "category":
        breakdown = category_breakdown(txns)
        if not breakdown:
            print("No expense data yet.")
            return
        print(f"{'Category':<16} {'Total Spent':>12}")
        print("-" * 30)
        for cat, amount in breakdown.items():
            print(f"{cat:<16} {amount:>12.2f}")

    elif args.report_type == "trend":
        trend = monthly_trend(txns)
        if not trend:
            print("No transaction data yet.")
            return
        print(f"{'Month':<10} {'Income':>10} {'Expenses':>10} {'Net':>10}")
        print("-" * 42)
        for month, income, expenses in trend:
            print(f"{month:<10} {income:>10.2f} {expenses:>10.2f} {income - expenses:>10.2f}")

    elif args.report_type == "monthly":
        if not args.year or not args.month:
            print("Error: --year and --month are required for the 'monthly' report.", file=sys.stderr)
            sys.exit(1)
        summary = monthly_summary(txns, args.year, args.month)
        print(f"Summary for {args.year}-{args.month:02d}:")
        for key, value in summary.items():
            print(f"  {key}: {value}")


def cmd_export(db: Database, args: argparse.Namespace) -> None:
    txns: List[Transaction] = db.get_transactions()
    rows = [t.to_dict() for t in txns]

    if args.format == "json":
        with open(args.output_path, "w", encoding="utf-8") as f:
            json.dump(rows, f, indent=2)
    else:
        if not rows:
            print("Nothing to export — no transactions recorded yet.")
            return
        with open(args.output_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)

    print(f"Exported {len(rows)} transaction(s) to {args.output_path} ({args.format.upper()})")


COMMAND_HANDLERS = {
    "add-account": cmd_add_account,
    "list-accounts": cmd_list_accounts,
    "add-transaction": cmd_add_transaction,
    "list-transactions": cmd_list_transactions,
    "delete-transaction": cmd_delete_transaction,
    "report": cmd_report,
    "export": cmd_export,
}


def main(argv: Optional[List[str]] = None) -> None:
    parser = build_parser()
    args = parser.parse_args(argv)

    db = Database(args.db)
    try:
        handler = COMMAND_HANDLERS[args.command]
        handler(db, args)
    finally:
        db.close()


if __name__ == "__main__":
    main()
