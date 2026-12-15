-- ==========================================
-- PERSONAL EXPENSE TRACKER AND BUDGET DASHBOARD
-- DATABASE SCHEMA (SQLite)
-- ==========================================

-- 1. CATEGORIES TABLE

CREATE TABLE IF NOT EXISTS Categories (
    Category_ID INTEGER PRIMARY KEY,
    Category_Name TEXT NOT NULL UNIQUE,
    Category_Type TEXT NOT NULL
        CHECK (Category_Type IN ('Income', 'Expense'))
);


-- 2. TRANSACTIONS TABLE

CREATE TABLE IF NOT EXISTS Transactions (
    Transaction_ID INTEGER PRIMARY KEY,
    Date TEXT,
    Description TEXT,
    Income REAL DEFAULT 0 CHECK (Income >= 0),
    Expense REAL DEFAULT 0 CHECK (Expense >= 0),
    Category_ID INTEGER,
    Payment_Method TEXT,

    FOREIGN KEY (Category_ID)
        REFERENCES Categories(Category_ID)
);


-- 3. BUDGETS TABLE

CREATE TABLE IF NOT EXISTS Budgets (
    Budget_ID INTEGER PRIMARY KEY,
    Month TEXT NOT NULL,
    Category_ID INTEGER,
    Planned_Budget REAL NOT NULL
        CHECK (Planned_Budget >= 0),

    FOREIGN KEY (Category_ID)
        REFERENCES Categories(Category_ID)
);


-- 4. INDEXES

CREATE INDEX IF NOT EXISTS idx_transaction_date
ON Transactions(Date);

CREATE INDEX IF NOT EXISTS idx_transaction_category
ON Transactions(Category_ID);

CREATE INDEX IF NOT EXISTS idx_budget_month
ON Budgets(Month);


-- ==========================================
-- DATABASE SCHEMA COMPLETED
-- ==========================================