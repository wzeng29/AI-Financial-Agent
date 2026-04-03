from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from config import EXPENSES_CSV


def build_report_snapshot(expenses_csv=EXPENSES_CSV):
    if not Path(expenses_csv).exists():
        return {
            "expense_count": 0,
            "total_amount": 0.0,
            "monthly_summary": {},
            "top_categories": {},
        }

    df = pd.read_csv(expenses_csv)
    if df.empty:
        return {
            "expense_count": 0,
            "total_amount": 0.0,
            "monthly_summary": {},
            "top_categories": {},
        }

    df["Date"] = pd.to_datetime(df["Date"])
    df["Month"] = df["Date"].dt.to_period("M").astype(str)
    monthly_summary = (
        df.groupby(["Month", "Category"])["Amount"].sum().unstack(fill_value=0).round(2)
    )
    top_categories = df.groupby("Category")["Amount"].sum().sort_values(ascending=False).head(5)

    return {
        "expense_count": int(len(df)),
        "total_amount": round(float(df["Amount"].sum()), 2),
        "monthly_summary": monthly_summary.to_dict(),
        "top_categories": {key: round(float(value), 2) for key, value in top_categories.items()},
    }


def show_summary(expenses_csv=EXPENSES_CSV):
    if not Path(expenses_csv).exists():
        print(f"No expense file found at {expenses_csv}")
        return

    df = pd.read_csv(expenses_csv)
    df["Date"] = pd.to_datetime(df["Date"])
    df["Month"] = df["Date"].dt.to_period("M").astype(str)
    summary = df.groupby(["Month", "Category"])["Amount"].sum().unstack(fill_value=0)

    print("\nMonthly Expense Summary:\n")
    print(summary)


def visualize_expenses(expenses_csv=EXPENSES_CSV):
    if not Path(expenses_csv).exists():
        print(f"No expense file found at {expenses_csv}")
        return

    df = pd.read_csv(expenses_csv)
    category_sum = df.groupby("Category")["Amount"].sum()
    amount_total = category_sum.sum()

    plt.figure(figsize=(10, 10))
    plt.pie(
        category_sum,
        labels=category_sum.index.tolist(),
        autopct=lambda p: f"{p:.1f}%\n${p * amount_total / 100:.2f}",
        startangle=90,
        textprops={"fontsize": 10},
        pctdistance=0.7,
    )
    plt.title("Expense Distribution by Category")
    plt.ylabel("Amount")
    plt.show()


def show_transactions_by_category(expenses_csv=EXPENSES_CSV):
    if not Path(expenses_csv).exists():
        print(f"No expense file found at {expenses_csv}")
        return

    df = pd.read_csv(expenses_csv)
    df["Date"] = pd.to_datetime(df["Date"]).dt.strftime("%Y-%m-%d")
    df = df.sort_values(["Category", "Date"])

    print("\nTransaction Details By Category:\n")

    for category, group in df.groupby("Category"):
        print(f"\n{category}")
        print("------------------------")

        for _, row in group.iterrows():
            print(f"{row['Date']} | {row['Description']} | ${row['Amount']:.2f}")
