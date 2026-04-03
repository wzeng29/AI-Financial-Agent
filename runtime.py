from pathlib import Path

import pandas as pd

from config import EXPENSES_CSV
from config import INBOX_DIR
from importer import import_expenses_from_file
from reporting import build_report_snapshot, show_summary, show_transactions_by_category, visualize_expenses
from storage import has_processed_file, mark_file_processed, save_transactions


class BudgetRuntime:
    def __init__(self, inbox_dir=INBOX_DIR):
        self.inbox_path = Path(inbox_dir)

    def list_new_csv_files(self):
        self.inbox_path.mkdir(parents=True, exist_ok=True)
        files = []

        for file_path in sorted(self.inbox_path.glob("*.csv")):
            files.append(
                {
                    "filename": file_path.name,
                    "already_processed": has_processed_file(file_path),
                }
            )

        return {
            "inbox_dir": str(self.inbox_path),
            "files": files,
            "new_files": [item["filename"] for item in files if not item["already_processed"]],
        }

    def process_csv_file(self, filename):
        file_path = self.inbox_path / filename
        if not file_path.exists():
            return {"error": f"File not found: {filename}"}

        if has_processed_file(file_path):
            return {
                "filename": filename,
                "status": "already_processed",
                "saved_count": 0,
                "skipped_count": 0,
            }

        transactions = import_expenses_from_file(file_path)
        saved_count = save_transactions(transactions)
        mark_file_processed(file_path)

        preview = [
            {
                "Date": row["Date"],
                "Category": row["Category"],
                "Description": row["Description"],
                "Amount": row["Amount"],
            }
            for row in transactions[:5]
        ]

        return {
            "filename": filename,
            "status": "processed",
            "transaction_count": len(transactions),
            "saved_count": saved_count,
            "skipped_count": len(transactions) - saved_count,
            "preview": preview,
        }

    def process_all_new_csv_files(self):
        listing = self.list_new_csv_files()
        results = []
        saved_total = 0

        for filename in listing["new_files"]:
            result = self.process_csv_file(filename)
            results.append(result)
            saved_count = result.get("saved_count")
            saved_total += saved_count if isinstance(saved_count, int) else 0

        return {
            "processed_files": len(results),
            "saved_transactions": saved_total,
            "results": results,
        }

    def generate_report_snapshot(self):
        return build_report_snapshot()

    def get_transactions_by_category(self, category, month=None, limit=None):
        expenses_path = Path(EXPENSES_CSV)
        if not expenses_path.exists():
            return {
                "category": category,
                "month": month,
                "count": 0,
                "total_amount": 0.0,
                "transactions": [],
                "error": f"No expense file found at {expenses_path}",
            }

        df = pd.read_csv(expenses_path)
        if df.empty:
            return {
                "category": category,
                "month": month,
                "count": 0,
                "total_amount": 0.0,
                "transactions": [],
            }

        df["Date"] = pd.to_datetime(df["Date"])
        filtered_df = df[df["Category"].astype(str).str.casefold() == str(category).casefold()].copy()

        if month:
            filtered_df["Month"] = filtered_df["Date"].dt.to_period("M").astype(str)
            filtered_df = filtered_df[filtered_df["Month"] == month]

        filtered_df = filtered_df.sort_values(["Date", "Description"], ascending=[True, True])
        total_amount = round(float(filtered_df["Amount"].sum()), 2) if not filtered_df.empty else 0.0

        if limit is not None:
            filtered_df = filtered_df.head(limit)

        transactions = [
            {
                "Date": row["Date"].strftime("%Y-%m-%d"),
                "Category": row["Category"],
                "Description": row["Description"],
                "Amount": round(float(row["Amount"]), 2),
            }
            for _, row in filtered_df.iterrows()
        ]

        return {
            "category": category,
            "month": month,
            "count": len(transactions),
            "total_amount": total_amount,
            "transactions": transactions,
        }

    def display_reports(self, include_chart=False):
        show_summary()
        show_transactions_by_category()

        if include_chart:
            print("Opening expense category breakdown chart...")
            visualize_expenses()
