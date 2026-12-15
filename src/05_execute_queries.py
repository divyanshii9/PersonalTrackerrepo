from pathlib import Path
import sqlite3
import pandas as pd
import re

# ============================================================
# PERSONAL EXPENSE TRACKER
# SQL EXECUTION - 5 REQUIRED CSV OUTPUTS
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

DB_PATH = ROOT / "database" / "expense_tracker.db"
SQL_PATH = ROOT / "sql" / "analysis_queries.sql"

OUTPUT_DIR = ROOT / "reports" / "notebook_results"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# ============================================================
# 1. CHECK FILES
# ============================================================

if not DB_PATH.exists():
    raise FileNotFoundError(f"Database not found: {DB_PATH}")

if not SQL_PATH.exists():
    raise FileNotFoundError(f"SQL file not found: {SQL_PATH}")

# ============================================================
# 2. READ SQL QUERIES
# ============================================================

sql_content = SQL_PATH.read_text(encoding="utf-8")

pattern = re.compile(
    r"--\s*QUERY:\s*([a-zA-Z0-9_]+)\s*\n(.*?);",
    re.DOTALL | re.IGNORECASE
)

queries = dict(pattern.findall(sql_content))

required_queries = [
    "monthly_income_expense_savings",
    "category_wise_expenses",
    "budget_vs_actual",
    "recurring_expense_candidates",
    "monthly_spending_fluctuation"
]

missing = [
    q for q in required_queries
    if q not in queries
]

if missing:
    raise ValueError(f"Missing SQL queries: {missing}")

# ============================================================
# 3. CONNECT TO DATABASE
# ============================================================

conn = sqlite3.connect(
    f"file:{DB_PATH.as_posix()}?mode=ro",
    uri=True
)

# ============================================================
# 4. OUTPUT FILE MAPPING
# ============================================================

output_mapping = {
    "monthly_income_expense_savings":
        "monthly_financial_summary.csv",

    "category_wise_expenses":
        "category_spending.csv",

    "budget_vs_actual":
        "budget_analysis.csv",

    "recurring_expense_candidates":
        "recurring_expenses.csv",

    "monthly_spending_fluctuation":
        "monthly_category_fluctuations.csv"
}

# ============================================================
# 5. EXECUTE AND EXPORT
# ============================================================

print("\n========== SQL ANALYSIS ==========")

successful = 0

try:

    for query_name, output_name in output_mapping.items():

        print(f"\nExecuting: {query_name}")

        df = pd.read_sql_query(
            queries[query_name],
            conn
        )

        output_path = OUTPUT_DIR / output_name

        df.to_csv(
            output_path,
            index=False
        )

        successful += 1

        print("Status: SUCCESS")
        print("Rows:", len(df))
        print("Output:", output_name)

finally:
    conn.close()

# ============================================================
# 6. FINAL SUMMARY
# ============================================================

print("\n========== EXECUTION SUMMARY ==========")

print("Queries executed:", successful)
print("CSV files generated:", successful)
print("Output folder:", OUTPUT_DIR)

print("\nGenerated files:")

for filename in output_mapping.values():
    print("-", filename)

print("\nSQL EXECUTION COMPLETED SUCCESSFULLY!")