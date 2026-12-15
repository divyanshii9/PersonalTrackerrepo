import sqlite3
import pandas as pd
import shutil
import json

from pathlib import Path
from datetime import datetime


# ==========================================
# 1. PROJECT PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

CLEAN_DIR = BASE_DIR / "clean"
SQL_DIR = BASE_DIR / "sql"
DB_DIR = BASE_DIR / "database"
REPORTS_DIR = BASE_DIR / "reports"

DB_DIR.mkdir(exist_ok=True)
REPORTS_DIR.mkdir(exist_ok=True)

DB_PATH = DB_DIR / "expense_tracker.db"
SCHEMA_PATH = SQL_DIR / "schema.sql"

# ONE KPI FILE ONLY
KPI_PATH = REPORTS_DIR / "kpis.json"


# ==========================================
# 2. KPI JSON UPDATE FUNCTION
# ==========================================

def update_kpi_json(database_data):

    # Do not create another KPI file
    if not KPI_PATH.exists():
        raise FileNotFoundError(
            f"Existing KPI file not found: {KPI_PATH}\n"
            "Run 02_clean_data.py first."
        )

    # Read existing KPI JSON
    with open(KPI_PATH, "r", encoding="utf-8") as file:
        kpi_data = json.load(file)

    # Update ONLY database_loading
    kpi_data["database_loading"] = database_data

    # Update timestamp
    kpi_data["generated_at"] = datetime.now().isoformat(
        timespec="seconds"
    )

    # Save into the SAME file
    with open(KPI_PATH, "w", encoding="utf-8") as file:
        json.dump(kpi_data, file, indent=4)

    print(f"\nExisting KPI JSON updated: {KPI_PATH}")


# ==========================================
# 3. CHECK REQUIRED FILES
# ==========================================

required_files = [
    CLEAN_DIR / "transactions_clean.xlsx",
    CLEAN_DIR / "budgets_clean.xlsx",
    CLEAN_DIR / "categories_clean.xlsx",
    SCHEMA_PATH,
    KPI_PATH
]

for file_path in required_files:

    if not file_path.exists():
        raise FileNotFoundError(
            f"Required file not found: {file_path}"
        )


# ==========================================
# 4. READ CLEANED EXCEL FILES
# ==========================================

transactions = pd.read_excel(
    CLEAN_DIR / "transactions_clean.xlsx"
)

budgets = pd.read_excel(
    CLEAN_DIR / "budgets_clean.xlsx"
)

categories = pd.read_excel(
    CLEAN_DIR / "categories_clean.xlsx"
)

print("Cleaned Excel files loaded successfully.")


# ==========================================
# 5. VALIDATE CATEGORY DATA
# ==========================================

if categories["Category_ID"].duplicated().any():
    raise ValueError("Duplicate Category_ID found.")

if categories["Category_Name"].duplicated().any():
    raise ValueError("Duplicate Category_Name found.")


category_map = dict(
    zip(
        categories["Category_Name"],
        categories["Category_ID"]
    )
)


# Validate transaction categories

for category in transactions["Category"]:

    if category not in category_map:
        raise ValueError(
            f"Unknown transaction category: {category}"
        )


# Validate budget categories

for category in budgets["Category"]:

    if category not in category_map:
        raise ValueError(
            f"Unknown budget category: {category}"
        )


# ==========================================
# 6. PREPARE TRANSACTION DATA
# ==========================================

transaction_records = []

for _, row in transactions.iterrows():

    date_value = pd.to_datetime(
        row["Date"],
        errors="coerce"
    )

    if pd.isna(date_value):
        date_value = None
    else:
        date_value = date_value.strftime("%Y-%m-%d")

    income = (
        float(row["Income"])
        if pd.notna(row["Income"])
        else 0
    )

    expense = (
        float(row["Expense"])
        if pd.notna(row["Expense"])
        else 0
    )

    transaction_records.append((

        int(row["Transaction_ID"]),
        date_value,
        row["Description"],
        income,
        expense,
        int(category_map[row["Category"]]),
        row["Payment_Method"]

    ))


# ==========================================
# 7. PREPARE BUDGET DATA
# ==========================================

budget_records = []

for _, row in budgets.iterrows():

    budget_records.append((

        int(row["Budget_ID"]),
        str(row["Month"]),
        int(category_map[row["Category"]]),
        float(row["Planned_Budget"])

    ))


# ==========================================
# 8. INITIALIZE DATABASE KPI
# ==========================================

database_kpi = {

    "categories_loaded": 0,
    "transactions_loaded": 0,
    "budgets_loaded": 0,
    "records_loaded": 0,
    "foreign_key_errors": 0,
    "transactions_with_null_date": 0,
    "status": "Pending",
    "database_path": str(DB_PATH),
    "loaded_at": None

}


# ==========================================
# 9. BACKUP PREVIOUS DATABASE
# ==========================================

if DB_PATH.exists():

    timestamp = datetime.now().strftime(
        "%Y%m%d_%H%M%S"
    )

    backup_path = (
        DB_DIR /
        f"expense_tracker_backup_{timestamp}.db"
    )

    shutil.copy2(
        DB_PATH,
        backup_path
    )

    print("Previous database backed up successfully.")


# ==========================================
# 10. CREATE DATABASE AND TABLES
# ==========================================

connection = sqlite3.connect(DB_PATH)

try:

    connection.execute(
        "PRAGMA foreign_keys = ON"
    )

    with open(
        SCHEMA_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        schema = file.read()

    connection.executescript(schema)


    # ==========================================
    # 11. INSERT CATEGORIES
    # ==========================================

    connection.executemany(

        """
        INSERT INTO Categories
        (Category_ID, Category_Name, Category_Type)
        VALUES (?, ?, ?)
        """,

        [
            (
                int(row.Category_ID),
                row.Category_Name,
                row.Category_Type
            )

            for row in categories.itertuples(
                index=False
            )
        ]

    )


    # ==========================================
    # 12. INSERT TRANSACTIONS
    # ==========================================

    connection.executemany(

        """
        INSERT INTO Transactions
        (
            Transaction_ID,
            Date,
            Description,
            Income,
            Expense,
            Category_ID,
            Payment_Method
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,

        transaction_records

    )


    # ==========================================
    # 13. INSERT BUDGETS
    # ==========================================

    connection.executemany(

        """
        INSERT INTO Budgets
        (
            Budget_ID,
            Month,
            Category_ID,
            Planned_Budget
        )
        VALUES (?, ?, ?, ?)
        """,

        budget_records

    )


    connection.commit()


    # ==========================================
    # 14. VERIFY DATABASE
    # ==========================================

    print("\n========== DATABASE VERIFICATION ==========")

    counts = {}

    for table in [
        "Categories",
        "Transactions",
        "Budgets"
    ]:

        count = connection.execute(

            f"SELECT COUNT(*) FROM {table}"

        ).fetchone()[0]

        counts[table] = count

        print(f"{table}: {count} records")


    # Foreign key validation

    foreign_key_errors = connection.execute(
        "PRAGMA foreign_key_check"
    ).fetchall()

    print(
        "Foreign key errors:",
        len(foreign_key_errors)
    )


    # NULL date validation

    missing_date = connection.execute(

        """
        SELECT COUNT(*)
        FROM Transactions
        WHERE Date IS NULL
        """

    ).fetchone()[0]

    print(
        "Transactions with NULL date:",
        missing_date
    )


    if foreign_key_errors:
        raise ValueError(
            "Foreign key validation failed."
        )


    # ==========================================
    # 15. UPDATE DATABASE KPI
    # ==========================================

    database_kpi = {

        "categories_loaded": int(
            counts["Categories"]
        ),

        "transactions_loaded": int(
            counts["Transactions"]
        ),

        "budgets_loaded": int(
            counts["Budgets"]
        ),

        "records_loaded": int(
            sum(counts.values())
        ),

        "foreign_key_errors": int(
            len(foreign_key_errors)
        ),

        "transactions_with_null_date": int(
            missing_date
        ),

        "status": "Success",

        "database_path": str(DB_PATH),

        "loaded_at": datetime.now().isoformat(
            timespec="seconds"
        )

    }


    # Update SAME kpis.json
    update_kpi_json(database_kpi)

    print("\nDATABASE LOADED SUCCESSFULLY!")


except Exception as error:

    connection.rollback()

    database_kpi["status"] = "Failed"
    database_kpi["error"] = str(error)

    database_kpi["loaded_at"] = datetime.now().isoformat(
        timespec="seconds"
    )

    # Update same KPI file with failure status
    update_kpi_json(database_kpi)

    raise


finally:

    connection.close()


# ==========================================
# 16. FINAL OUTPUT
# ==========================================

print("\n========== FINAL SUMMARY ==========")

print(
    "Total records loaded:",
    database_kpi["records_loaded"]
)

print(
    "Database status:",
    database_kpi["status"]
)

print(
    "KPI file:",
    KPI_PATH
)

print("===================================")