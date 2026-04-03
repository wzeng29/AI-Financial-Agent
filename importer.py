import csv
from datetime import datetime
from pathlib import Path

from categorizer import categorize_expense, warm_category_cache
from config import EXPENSES_CSV, SOURCE_CSV




def import_expenses_from_file(file_path):
    file_path = Path(file_path)
    if not file_path.exists():
        print(f"Source file not found: {file_path}")
        return []

    pending_rows = []

    with file_path.open(newline="", encoding="utf-8-sig") as csv_file:
        reader = csv.DictReader(csv_file)

        for row in reader:
            amount_text = (row.get("CAD$") or "").strip()
            description_1 = (row.get("Description 1") or "").strip()
            description_2 = (row.get("Description 2") or "").strip()

            if not amount_text:
                continue

            amount = float(amount_text)
            if amount >= 0:
                continue

            description = " ".join(part for part in [description_1, description_2] if part).strip()
            date = datetime.strptime(row["Transaction Date"], "%m/%d/%Y").strftime("%Y-%m-%d")

            pending_rows.append({
                "Date": date,
                "Description": description,
                "Amount": abs(amount),
            })

    warm_category_cache(row["Description"] for row in pending_rows)

    return [
        {
            "Date": row["Date"],
            "Category": categorize_expense(row["Description"]),
            "Description": row["Description"],
            "Amount": row["Amount"],
        }
        for row in pending_rows
    ]


def import_expenses_from_csv(source_csv=SOURCE_CSV, expenses_csv=EXPENSES_CSV):
    # Kept for backwards compatibility with the earlier single-file flow.
    _ = expenses_csv
    return import_expenses_from_file(source_csv)
