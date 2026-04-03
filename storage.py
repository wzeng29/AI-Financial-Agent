from hashlib import md5
from pathlib import Path

import pandas as pd

from config import EXPENSES_CSV, PROCESSED_FILES_CSV


EXPENSE_COLUMNS = ["Date", "Category", "Description", "Amount"]


def _transaction_key(row):
    description = str(row["Description"]).strip().lower()
    return f'{row["Date"]}|{description}|{float(row["Amount"]):.2f}'


def _file_hash(file_path):
    return md5(Path(file_path).read_bytes()).hexdigest()


def ensure_expenses_file(expenses_csv=EXPENSES_CSV):
    expenses_path = Path(expenses_csv)
    if expenses_path.exists():
        return

    expenses_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(columns=EXPENSE_COLUMNS).to_csv(expenses_path, index=False)


def has_processed_file(file_path, processed_files_csv=PROCESSED_FILES_CSV):
    processed_path = Path(processed_files_csv)
    if not processed_path.exists():
        return False

    processed_df = pd.read_csv(processed_path)
    if processed_df.empty or "file_hash" not in processed_df.columns:
        return False

    return _file_hash(file_path) in set(processed_df["file_hash"].astype(str))


def mark_file_processed(file_path, processed_files_csv=PROCESSED_FILES_CSV):
    processed_path = Path(processed_files_csv)
    processed_path.parent.mkdir(parents=True, exist_ok=True)

    record = pd.DataFrame(
        [
            {
                "filename": Path(file_path).name,
                "file_hash": _file_hash(file_path),
            }
        ]
    )
    header_needed = not processed_path.exists()
    record.to_csv(processed_path, mode="a", header=header_needed, index=False)


def save_transactions(transactions, expenses_csv=EXPENSES_CSV):
    if not transactions:
        return 0

    ensure_expenses_file(expenses_csv)

    expenses_path = Path(expenses_csv)
    existing_df = pd.read_csv(expenses_path)
    if existing_df.empty:
        existing_df = pd.DataFrame(columns=EXPENSE_COLUMNS)
        existing_keys = set()
    else:
        existing_keys = set(existing_df.apply(_transaction_key, axis=1))

    new_df = pd.DataFrame(transactions, columns=EXPENSE_COLUMNS)
    new_df["_key"] = new_df.apply(_transaction_key, axis=1)
    deduped_df = new_df[~new_df["_key"].isin(existing_keys)].drop(columns=["_key"])

    if deduped_df.empty:
        return 0

    combined_df = pd.concat([existing_df, deduped_df], ignore_index=True)
    combined_df.to_csv(expenses_path, index=False)
    return len(deduped_df)


def reset_expenses_file(expenses_csv=EXPENSES_CSV):
    expenses_path = Path(expenses_csv)
    expenses_path.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(columns=EXPENSE_COLUMNS).to_csv(expenses_path, index=False)
