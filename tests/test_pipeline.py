from pathlib import Path
import sqlite3
import pandas as pd
import re

# ==========================================================
# PERSONAL EXPENSE TRACKER - PROJECT VALIDATION
# Read-only testing. Does not modify project data.
# ==========================================================

ROOT = Path(__file__).resolve().parents[1]

CLEAN_DIR = ROOT / "clean"
DB_PATH = ROOT / "database" / "expense_tracker.db"
SQL_PATH = ROOT / "sql" / "analysis_queries.sql"
OUTPUT_DIR = ROOT / "reports" / "notebook_results"
APP_PATH = ROOT / "app" / "app.py"

results = []


def check(name, condition, detail=""):
    status = "PASS" if condition else "FAIL"
    results.append((name, status, detail))

    print(f"[{status}] {name}")

    if detail:
        print(f"       {detail}")


print("\n========================================")
print(" PERSONAL EXPENSE TRACKER - TEST REPORT")
print("========================================\n")

print("Project Root:", ROOT)


# ----------------------------------------------------------
# 1. PROJECT FILE VALIDATION
# ----------------------------------------------------------

required_files = {
    "Transactions cleaned file": CLEAN_DIR / "transactions_clean.xlsx",
    "Budgets cleaned file": CLEAN_DIR / "budgets_clean.xlsx",
    "Categories cleaned file": CLEAN_DIR / "categories_clean.xlsx",
    "SQLite database": DB_PATH,
    "SQL analysis file": SQL_PATH,
    "Streamlit application": APP_PATH
}

for name, path in required_files.items():

    check(
        name,
        path.is_file(),
        f"Path: {path}"
    )


# ----------------------------------------------------------
# 2. CLEANED DATA VALIDATION
# ----------------------------------------------------------

clean_files = {
    "Transactions": CLEAN_DIR / "transactions_clean.xlsx",
    "Budgets": CLEAN_DIR / "budgets_clean.xlsx",
    "Categories": CLEAN_DIR / "categories_clean.xlsx"
}

dataframes = {}

for name, path in clean_files.items():

    if not path.is_file():
        check(f"{name} file readable", False, "File not found")
        continue

    try:
        df = pd.read_excel(path)
        dataframes[name] = df

        check(
            f"{name} file readable",
            True,
            f"Rows: {len(df)}, Columns: {len(df.columns)}"
        )

        duplicates = int(df.duplicated().sum())

        check(
            f"{name} duplicate rows",
            duplicates == 0,
            f"Duplicates: {duplicates}"
        )

        duplicate_ids = int(df.iloc[:, 0].duplicated().sum())

        check(
            f"{name} duplicate IDs",
            duplicate_ids == 0,
            f"Duplicate IDs: {duplicate_ids}"
        )

        missing = int(df.isnull().sum().sum())

        check(
            f"{name} missing values",
            missing == 0,
            f"Missing cells: {missing}"
        )

        numeric = df.select_dtypes(include="number")
        negative = int((numeric < 0).sum().sum())

        check(
            f"{name} negative numeric values",
            negative == 0,
            f"Negative values: {negative}"
        )

    except Exception as e:
        check(f"{name} file readable", False, str(e))


# ----------------------------------------------------------
# 3. DATABASE VALIDATION
# ----------------------------------------------------------

if DB_PATH.is_file():

    conn = None

    try:
        conn = sqlite3.connect(
            f"file:{DB_PATH.as_posix()}?mode=ro",
            uri=True
        )

        tables = [
            "Transactions",
            "Budgets",
            "Categories"
        ]

        for table in tables:

            count = conn.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

            check(
                f"Database table: {table}",
                count > 0,
                f"Records: {count}"
            )

        fk_errors = conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

        check(
            "Foreign key validation",
            len(fk_errors) == 0,
            f"Errors: {len(fk_errors)}"
        )

        for table, column in [
            ("Transactions", "Transaction_ID"),
            ("Budgets", "Budget_ID"),
            ("Categories", "Category_ID")
        ]:

            duplicates = conn.execute(
                f"""
                SELECT COUNT(*)
                FROM (
                    SELECT {column}
                    FROM {table}
                    GROUP BY {column}
                    HAVING COUNT(*) > 1
                )
                """
            ).fetchone()[0]

            check(
                f"{table} duplicate IDs",
                duplicates == 0,
                f"Duplicate IDs: {duplicates}"
            )

        for table, column in [
            ("Transactions", "Income"),
            ("Transactions", "Expense"),
            ("Budgets", "Planned_Budget")
        ]:

            negative = conn.execute(
                f"""
                SELECT COUNT(*)
                FROM {table}
                WHERE {column} < 0
                """
            ).fetchone()[0]

            check(
                f"{table}.{column} non-negative",
                negative == 0,
                f"Invalid records: {negative}"
            )

    except Exception as e:
        check("Database validation", False, str(e))

    finally:
        if conn:
            conn.close()


# ----------------------------------------------------------
# 4. SQL QUERY VALIDATION
# ----------------------------------------------------------

if SQL_PATH.is_file() and DB_PATH.is_file():

    try:
        sql_text = SQL_PATH.read_text(encoding="utf-8")

        queries = re.findall(
            r"--\s*QUERY:\s*([a-zA-Z0-9_]+)\s*\n(.*?);",
            sql_text,
            re.IGNORECASE | re.DOTALL
        )

        check(
            "SQL query count",
            len(queries) == 11,
            f"Queries found: {len(queries)}"
        )

        conn = sqlite3.connect(
            f"file:{DB_PATH.as_posix()}?mode=ro",
            uri=True
        )

        try:
            for query_name, query in queries:

                try:
                    pd.read_sql_query(query, conn)

                    check(
                        f"SQL: {query_name}",
                        True,
                        "Executed successfully"
                    )

                except Exception as e:
                    check(
                        f"SQL: {query_name}",
                        False,
                        str(e)
                    )

        finally:
            conn.close()

    except Exception as e:
        check("SQL validation", False, str(e))


# ----------------------------------------------------------
# 5. ANALYSIS CSV VALIDATION
# ----------------------------------------------------------

expected_csvs = [
    "budget_analysis.csv",
    "category_spending.csv",
    "monthly_category_fluctuations.csv",
    "monthly_financial_summary.csv",
    "recurring_expenses.csv"
]

for filename in expected_csvs:

    path = OUTPUT_DIR / filename

    if not path.is_file():
        check(
            f"CSV: {filename}",
            False,
            f"File not found: {path}"
        )
        continue

    try:
        df = pd.read_csv(path)

        check(
            f"CSV: {filename}",
            not df.empty,
            f"Rows: {len(df)}, Columns: {len(df.columns)}"
        )

    except Exception as e:
        check(f"CSV: {filename}", False, str(e))


# ----------------------------------------------------------
# 6. FINAL TEST SUMMARY
# ----------------------------------------------------------

passed = sum(
    status == "PASS"
    for _, status, _ in results
)

failed = sum(
    status == "FAIL"
    for _, status, _ in results
)

print("\n========================================")
print(" FINAL VALIDATION SUMMARY")
print("========================================")

print(f"Total checks : {len(results)}")
print(f"Passed       : {passed}")
print(f"Failed       : {failed}")

if failed == 0:
    print("\nALL TESTS PASSED SUCCESSFULLY!")
else:
    print("\nSOME TESTS FAILED. CHECK THE ERRORS ABOVE.")

print("========================================")