import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "csv"
SOURCE_CSV = str(DATA_DIR / "raw.csv")
EXPENSES_CSV = str(DATA_DIR / "expenses.csv")
CATEGORY_CACHE_CSV = str(DATA_DIR / "category_cache.csv")
INBOX_DIR = str(DATA_DIR / "inbox")
PROCESSED_FILES_CSV = str(DATA_DIR / "processed_files.csv")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5-nano")
AGENT_MODEL = os.getenv("AGENT_MODEL", OPENAI_MODEL)
MAX_WORKERS = int(os.getenv("CATEGORY_MAX_WORKERS", "5"))
RAG_TOP_K = int(os.getenv("CATEGORY_RAG_TOP_K", "3"))
RAG_AUTO_MATCH_THRESHOLD = float(os.getenv("CATEGORY_RAG_AUTO_MATCH_THRESHOLD", "0.9"))

EXPENSE_CATEGORIES = [
    "Salary",
    "GST/HST Refund",
    "Rent",
    "Insurance",
    "ChatGPT",
    "Phone Koodo",
    "Gym Fit4Less",
    "Utilities",
    "Gas & Parking",
    "Grocery",
    "Haircut",
    "Shopping",
    "Dining",
    "Entertainment",
    "buffer",
    "Investment (tfsa)",
    "Savings account",
    "N/A",
]
