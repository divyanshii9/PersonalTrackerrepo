from pathlib import Path
import pandas as pd
import json
from datetime import datetime

# ============================================================
# PERSONAL EXPENSE TRACKER
# COMPLETE DATA CLEANING + SINGLE KPI JSON
#
# Run:
# py -3.15 src/02_clean_data.py
#
# KPI FILE:
# reports/kpis.json
# ============================================================

ROOT = Path(__file__).resolve().parents[1]

# ============================================================
# 1. DETECT RAW DATA
# ============================================================

if (ROOT / "raw" / "transactions.xlsx").exists():

    RAW = ROOT / "raw"
    CLEAN = ROOT / "clean"

    TRANSACTION_FILE = "transactions.xlsx"
    BUDGET_FILE = "budget.xlsx"
    CATEGORY_FILE = "category.xlsx"

    OUTPUT_FORMAT = "xlsx"

elif (ROOT / "data" / "raw" / "transactions.csv").exists():

    RAW = ROOT / "data" / "raw"
    CLEAN = ROOT / "data" / "clean"

    TRANSACTION_FILE = "transactions.csv"
    BUDGET_FILE = "budgets.csv"
    CATEGORY_FILE = "category.csv"

    OUTPUT_FORMAT = "csv"

else:
    raise FileNotFoundError(
        "Could not find raw transaction data. Check your raw folder."
    )


REPORTS = ROOT / "reports"

CLEAN.mkdir(parents=True, exist_ok=True)
REPORTS.mkdir(parents=True, exist_ok=True)

KPI_PATH = REPORTS / "kpis.json"

quality_log = []
duplicate_logs = []
rejected_budget_rows = []


# ============================================================
# 2. HELPER FUNCTIONS
# ============================================================

def log(issue, rule, count):

    quality_log.append({
        "issue": issue,
        "rule_applied": rule,
        "rows_affected": int(count)
    })


def read_data(filename):

    path = RAW / filename

    if path.suffix.lower() == ".xlsx":
        return pd.read_excel(path)

    return pd.read_csv(path)


def save_data(df, filename):

    path = CLEAN / filename

    if OUTPUT_FORMAT == "xlsx":
        df.to_excel(path, index=False)
    else:
        df.to_csv(path, index=False)


def standardize_text(series):

    return (
        series.astype("string")
        .str.strip()
        .str.title()
        .replace("", pd.NA)
    )


def remove_exact_duplicates(df, label):

    duplicate_rows = df[
        df.duplicated(keep="first")
    ].copy()

    removed = len(duplicate_rows)

    if removed:

        duplicate_rows.insert(
            0,
            "Source_Table",
            label
        )

        duplicate_logs.append(duplicate_rows)

    result = df.drop_duplicates(
        keep="first"
    ).copy()

    log(
        f"{label}: exact duplicate rows",
        "Remove completely identical rows and record removed rows.",
        removed
    )

    return result


def check_unique_ids(df, id_column, label):

    conflicts = df[
        df[id_column].duplicated(keep=False)
    ]

    if not conflicts.empty:

        raise ValueError(
            f"{label} contains repeated {id_column} values "
            "with different data.\n"
            f"{conflicts.to_string(index=False)}"
        )


# ============================================================
# 3. TRANSACTIONS CLEANING
# ============================================================

transactions = read_data(TRANSACTION_FILE)

required = [
    "Transaction_ID",
    "Date",
    "Description",
    "Income",
    "Expense",
    "Category",
    "Payment_Method"
]

missing_columns = [
    c for c in required
    if c not in transactions.columns
]

if missing_columns:

    raise ValueError(
        f"Transactions file is missing columns: {missing_columns}"
    )


transactions["Transaction_ID"] = pd.to_numeric(
    transactions["Transaction_ID"],
    errors="raise"
).astype("int64")


# Standardize text

for col in [
    "Description",
    "Category",
    "Payment_Method"
]:

    transactions[col] = standardize_text(
        transactions[col]
    )


# Standardize payment methods

payment_map = {
    "Upi": "UPI",
    "Card": "Card",
    "Cash": "Cash",
    "Bank Transfer": "Bank Transfer"
}

transactions["Payment_Method"] = (
    transactions["Payment_Method"].replace(payment_map)
)


# Missing descriptions

missing_description = transactions["Description"].isna()

transactions.loc[
    missing_description,
    "Description"
] = "Unknown Description"

log(
    "Transactions: missing description",
    "Replace blank descriptions with Unknown Description.",
    missing_description.sum()
)


# Date cleaning

date_text = (
    transactions["Date"]
    .astype("string")
    .str.strip()
)

parsed_dates = pd.to_datetime(
    date_text,
    errors="coerce",
    format="mixed"
)

bad_dates = parsed_dates.isna()

transactions["Date"] = parsed_dates.dt.strftime(
    "%Y-%m-%d"
)

transactions.loc[
    bad_dates,
    "Date"
] = pd.NA

log(
    "Transactions: missing or invalid date",
    "Convert valid dates to YYYY-MM-DD; preserve invalid dates as blank.",
    bad_dates.sum()
)


# Income and Expense cleaning

for col in ["Income", "Expense"]:

    numeric = pd.to_numeric(
        transactions[col],
        errors="coerce"
    )

    invalid = numeric.isna()

    log(
        f"Transactions: missing or non-numeric {col}",
        f"Convert {col} to numeric; replace invalid values with 0.",
        invalid.sum()
    )

    transactions[col] = numeric.fillna(0)


# Negative income

negative_income = transactions["Income"] < 0

transactions.loc[
    negative_income,
    "Income"
] = 0

log(
    "Transactions: negative income",
    "Replace negative Income values with 0.",
    negative_income.sum()
)


# Negative expenses

negative_expense = transactions["Expense"] < 0

transactions.loc[
    negative_expense,
    "Expense"
] = 0

log(
    "Transactions: negative expense",
    "Replace negative Expense values with 0.",
    negative_expense.sum()
)


# Missing categories

missing_category = transactions["Category"].isna()

transactions.loc[
    missing_category,
    "Category"
] = "Unknown Category"

log(
    "Transactions: missing category",
    "Replace missing category with Unknown Category.",
    missing_category.sum()
)


# Standardize unexpected categories

allowed_source_categories = {
    "Salary",
    "Freelance",
    "Allowance",
    "Housing",
    "Food",
    "Transport",
    "Utilities",
    "Shopping",
    "Entertainment",
    "Education",
    "Subscriptions",
    "Healthcare",
    "Unknown Category"
}

unknown_mask = ~transactions["Category"].isin(
    allowed_source_categories
)

transactions.loc[
    unknown_mask,
    "Category"
] = "Unknown Category"

log(
    "Transactions: unrecognized category",
    "Map unrecognized categories to Unknown Category.",
    unknown_mask.sum()
)


# Remove duplicates and validate IDs

transactions = remove_exact_duplicates(
    transactions,
    "Transactions"
)

check_unique_ids(
    transactions,
    "Transaction_ID",
    "Transactions"
)


# ============================================================
# 4. BUDGETS CLEANING
# ============================================================

budgets = read_data(BUDGET_FILE)

required = [
    "Budget_ID",
    "Month",
    "Category",
    "Planned_Budget"
]

missing_columns = [
    c for c in required
    if c not in budgets.columns
]

if missing_columns:

    raise ValueError(
        f"Budgets file is missing columns: {missing_columns}"
    )


budgets["Budget_ID"] = pd.to_numeric(
    budgets["Budget_ID"],
    errors="raise"
).astype("int64")


budgets["Month"] = (
    budgets["Month"]
    .astype("string")
    .str.strip()
)

budgets["Category"] = standardize_text(
    budgets["Category"]
)


# Validate month format

month_ok = budgets["Month"].str.fullmatch(
    r"\d{4}-(0[1-9]|1[0-2])",
    na=False
)

bad_month_rows = budgets.loc[
    ~month_ok
].copy()

if not bad_month_rows.empty:

    bad_month_rows.insert(
        0,
        "Rejection_Reason",
        "Missing or invalid Month; cannot be loaded into Budgets table."
    )

    rejected_budget_rows.append(
        bad_month_rows
    )


log(
    "Budgets: missing or invalid month",
    "Exclude invalid-month records and save them in rejected_budget_rows.",
    (~month_ok).sum()
)

budgets = budgets.loc[
    month_ok
].copy()


# Missing budget category

missing_budget_category = budgets["Category"].isna()

budgets.loc[
    missing_budget_category,
    "Category"
] = "Unknown Category"

log(
    "Budgets: missing category",
    "Replace missing category with Unknown Category.",
    missing_budget_category.sum()
)


# Budget amount cleaning

budget_values = pd.to_numeric(
    budgets["Planned_Budget"],
    errors="coerce"
)

invalid_budget = budget_values.isna()

log(
    "Budgets: missing or non-numeric planned budget",
    "Replace missing or non-numeric budget values with 0.",
    invalid_budget.sum()
)

budgets["Planned_Budget"] = budget_values.fillna(0)


# Negative budget

negative_budget = budgets["Planned_Budget"] < 0

budgets.loc[
    negative_budget,
    "Planned_Budget"
] = 0

log(
    "Budgets: negative planned budget",
    "Replace negative planned budgets with 0.",
    negative_budget.sum()
)


# Remove duplicates and validate IDs

budgets = remove_exact_duplicates(
    budgets,
    "Budgets"
)

check_unique_ids(
    budgets,
    "Budget_ID",
    "Budgets"
)


# ============================================================
# 5. CATEGORIES CLEANING
# ============================================================

categories = read_data(CATEGORY_FILE)

required = [
    "Category_ID",
    "Category_Name",
    "Category_Type"
]

missing_columns = [
    c for c in required
    if c not in categories.columns
]

if missing_columns:

    raise ValueError(
        f"Categories file is missing columns: {missing_columns}"
    )


categories["Category_ID"] = pd.to_numeric(
    categories["Category_ID"],
    errors="raise"
).astype("int64")


categories["Category_Name"] = standardize_text(
    categories["Category_Name"]
)

categories["Category_Type"] = standardize_text(
    categories["Category_Type"]
)


# Missing category name

missing_name = categories["Category_Name"].isna()

categories.loc[
    missing_name,
    "Category_Name"
] = "Unknown Category"

log(
    "Categories: missing category name",
    "Replace missing names with Unknown Category.",
    missing_name.sum()
)


# Validate category type

income_names = {
    "Salary",
    "Freelance",
    "Allowance"
}

valid_types = {
    "Income",
    "Expense"
}

bad_type = ~categories["Category_Type"].isin(
    valid_types
)

inferred_type = categories["Category_Name"].map(
    lambda name: "Income"
    if name in income_names
    else "Expense"
)

categories.loc[
    bad_type,
    "Category_Type"
] = inferred_type[bad_type]

log(
    "Categories: missing or invalid category type",
    "Infer Income or Expense based on category name.",
    bad_type.sum()
)


# Remove duplicates and validate IDs

categories = remove_exact_duplicates(
    categories,
    "Categories"
)

check_unique_ids(
    categories,
    "Category_ID",
    "Categories"
)


# Check duplicate category names

duplicate_names = categories[
    categories["Category_Name"].duplicated(keep=False)
]

if not duplicate_names.empty:

    raise ValueError(
        "Categories contains repeated category names with different IDs.\n"
        + duplicate_names.to_string(index=False)
    )


# Automatically add missing referenced categories

required_categories = (
    set(transactions["Category"].dropna().astype(str))
    |
    set(budgets["Category"].dropna().astype(str))
)

existing_names = set(
    categories["Category_Name"].astype(str)
)

missing_names = sorted(
    required_categories - existing_names
)

next_id = (
    int(categories["Category_ID"].max()) + 1
    if not categories.empty else 1
)

new_category_rows = []

for name in missing_names:

    category_type = (
        "Income"
        if name in income_names
        else "Expense"
    )

    new_category_rows.append({

        "Category_ID": next_id,

        "Category_Name": name,

        "Category_Type": category_type

    })

    next_id += 1


if new_category_rows:

    categories = pd.concat(
        [
            categories,
            pd.DataFrame(new_category_rows)
        ],
        ignore_index=True
    )


log(
    "Categories: missing referenced categories added",
    "Automatically add categories used in transactions or budgets but absent from category master.",
    len(new_category_rows)
)


# Final relationship validation

category_names = set(
    categories["Category_Name"].astype(str)
)

missing_tx_refs = (
    set(transactions["Category"].astype(str))
    - category_names
)

missing_budget_refs = (
    set(budgets["Category"].astype(str))
    - category_names
)

if missing_tx_refs or missing_budget_refs:

    raise ValueError(
        f"Category relationship validation failed. "
        f"Transactions missing: {missing_tx_refs}; "
        f"Budgets missing: {missing_budget_refs}"
    )


if (
    categories["Category_ID"].duplicated().any()
    or categories["Category_Name"].duplicated().any()
):

    raise ValueError(
        "Final Categories table contains duplicate IDs or names."
    )


# ============================================================
# 6. SAVE CLEAN OUTPUTS
# ============================================================

save_data(
    transactions,
    f"transactions_clean.{OUTPUT_FORMAT}"
)

save_data(
    budgets,
    f"budgets_clean.{OUTPUT_FORMAT}"
)

save_data(
    categories,
    f"categories_clean.{OUTPUT_FORMAT}"
)


# ============================================================
# 7. QUALITY REPORT
# ============================================================

quality_report = pd.DataFrame(
    quality_log,
    columns=[
        "issue",
        "rule_applied",
        "rows_affected"
    ]
)

if OUTPUT_FORMAT == "xlsx":

    quality_report.to_excel(
        REPORTS / "data_quality_log.xlsx",
        index=False
    )

else:

    quality_report.to_csv(
        REPORTS / "data_quality_log.csv",
        index=False
    )


# ============================================================
# 8. DUPLICATE REPORT
# ============================================================

duplicate_report = (
    pd.concat(
        duplicate_logs,
        ignore_index=True
    )
    if duplicate_logs
    else pd.DataFrame(
        columns=["Source_Table"]
    )
)

if OUTPUT_FORMAT == "xlsx":

    duplicate_report.to_excel(
        REPORTS / "duplicate_resolution_log.xlsx",
        index=False
    )

else:

    duplicate_report.to_csv(
        REPORTS / "duplicate_resolution_log.csv",
        index=False
    )


# ============================================================
# 9. REJECTED BUDGET REPORT
# ============================================================

rejected_report = (
    pd.concat(
        rejected_budget_rows,
        ignore_index=True
    )
    if rejected_budget_rows
    else pd.DataFrame(
        columns=["Rejection_Reason"]
    )
)

if OUTPUT_FORMAT == "xlsx":

    rejected_report.to_excel(
        REPORTS / "rejected_budget_rows.xlsx",
        index=False
    )

else:

    rejected_report.to_csv(
        REPORTS / "rejected_budget_rows.csv",
        index=False
    )


# ============================================================
# 10. GENERATE COMPLETE KPI JSON
# ============================================================

# IMPORTANT:
# Preserve database_loading from the existing KPI file.
# Cleaning must not erase database loading information.

if KPI_PATH.exists():

    with open(
        KPI_PATH,
        "r",
        encoding="utf-8"
    ) as file:

        old_kpi = json.load(file)

    database_loading = old_kpi.get(
        "database_loading",
        {
            "records_loaded": 0,
            "foreign_key_errors": 0,
            "status": "Pending"
        }
    )

else:

    database_loading = {

        "categories_loaded": 0,

        "transactions_loaded": 0,

        "budgets_loaded": 0,

        "records_loaded": 0,

        "foreign_key_errors": 0,

        "transactions_with_null_date": 0,

        "status": "Pending"
    }


# Duplicate counts

duplicate_counts = {}

if (
    not duplicate_report.empty
    and "Source_Table" in duplicate_report.columns
):

    duplicate_counts = (
        duplicate_report["Source_Table"]
        .value_counts()
        .to_dict()
    )


# Financial calculations

total_income = float(
    transactions["Income"].sum()
)

total_expenses = float(
    transactions["Expense"].sum()
)

total_budget = float(
    budgets["Planned_Budget"].sum()
)

net_savings = (
    total_income - total_expenses
)

savings_rate = (
    (net_savings / total_income) * 100
    if total_income != 0
    else 0
)

budget_deviation = (
    total_expenses - total_budget
)

budget_utilization = (
    (total_expenses / total_budget) * 100
    if total_budget != 0
    else 0
)


# Complete KPI data

kpi_data = {

    "generated_at": datetime.now().isoformat(
        timespec="seconds"
    ),

    "data_cleaning": {

        "transactions_processed": int(
            len(transactions)
        ),

        "budgets_processed": int(
            len(budgets)
        ),

        "categories_processed": int(
            len(categories)
        ),

        "duplicate_rows_removed": int(
            sum(len(x) for x in duplicate_logs)
        ),

        "transaction_duplicates_removed": int(
            duplicate_counts.get("Transactions", 0)
        ),

        "budget_duplicates_removed": int(
            duplicate_counts.get("Budgets", 0)
        ),

        "category_duplicates_removed": int(
            duplicate_counts.get("Categories", 0)
        ),

        "rejected_budget_rows": int(
            len(rejected_report)
        ),

        "invalid_transaction_dates": int(
            transactions["Date"].isna().sum()
        )
    },

    "database_loading": database_loading,

    "financial_summary": {

        "total_income": round(
            total_income, 2
        ),

        "total_expenses": round(
            total_expenses, 2
        ),

        "net_savings": round(
            net_savings, 2
        ),

        "savings_rate_percent": round(
            savings_rate, 2
        ),

        "total_budget": round(
            total_budget, 2
        ),

        "budget_deviation": round(
            budget_deviation, 2
        ),

        "budget_utilization_percent": round(
            budget_utilization, 2
        )
    }
}


# Save the ONE KPI file

with open(
    KPI_PATH,
    "w",
    encoding="utf-8"
) as file:

    json.dump(
        kpi_data,
        file,
        indent=4
    )


# ============================================================
# 11. FINAL OUTPUT
# ============================================================

print("\n========== DATA CLEANING COMPLETED ==========")

print(
    f"Transactions ready for SQL: {len(transactions)}"
)

print(
    f"Budgets ready for SQL: {len(budgets)}"
)

print(
    f"Categories ready for SQL: {len(categories)}"
)

print(
    "Exact duplicate rows removed:",
    sum(len(x) for x in duplicate_logs)
)

print(
    "Budget rows rejected for invalid Month:",
    len(rejected_report)
)

print(
    "Transactions with blank/invalid Date:",
    int(transactions["Date"].isna().sum())
)

print("\n========== FINANCIAL SUMMARY ==========")

print(f"Total Income: ₹{total_income:,.2f}")

print(f"Total Expenses: ₹{total_expenses:,.2f}")

print(f"Net Savings: ₹{net_savings:,.2f}")

print(f"Savings Rate: {savings_rate:.2f}%")

print(f"Total Budget: ₹{total_budget:,.2f}")

print(f"Budget Deviation: ₹{budget_deviation:,.2f}")

print(f"Budget Utilization: {budget_utilization:.2f}%")

print("\n========== KPI FILE ==========")

print(f"Single KPI file: {KPI_PATH}")

print("Sections:")

print("1. data_cleaning")

print("2. database_loading")

print("3. financial_summary")

print("\nQuality reports:", REPORTS)

print("Clean files:", CLEAN)

print("Raw files were not modified.")

print("=============================================")