-- PERSONAL EXPENSE TRACKER AND BUDGET DASHBOARD
-- 10 focused analyses aligned with the project synopsis.
-- Run using: py -3.15 src/05_execute_queries.py

-- QUERY: total_financial_summary
SELECT
    ROUND(COALESCE(SUM(Income), 0), 2) AS Total_Income,
    ROUND(COALESCE(SUM(Expense), 0), 2) AS Total_Expenses,
    ROUND(COALESCE(SUM(Income - Expense), 0), 2) AS Net_Savings,
    ROUND(
        100.0 * COALESCE(SUM(Income - Expense), 0) /
        NULLIF(SUM(Income), 0), 2
    ) AS Savings_Rate_Percent
FROM Transactions
WHERE Date IS NOT NULL;

-- QUERY: monthly_income_expense_savings
SELECT
    strftime('%Y-%m', Date) AS Month,
    ROUND(SUM(Income), 2) AS Total_Income,
    ROUND(SUM(Expense), 2) AS Total_Expenses,
    ROUND(SUM(Income - Expense), 2) AS Net_Savings
FROM Transactions
WHERE Date IS NOT NULL
GROUP BY strftime('%Y-%m', Date)
ORDER BY Month;

-- QUERY: category_wise_expenses
SELECT
    C.Category_Name,
    ROUND(SUM(T.Expense), 2) AS Total_Expense,
    COUNT(T.Transaction_ID) AS Transaction_Count,
    ROUND(AVG(T.Expense), 2) AS Average_Expense
FROM Transactions T
JOIN Categories C ON T.Category_ID = C.Category_ID
WHERE T.Expense > 0
GROUP BY C.Category_ID, C.Category_Name
ORDER BY Total_Expense DESC;

-- QUERY: monthly_category_spending
SELECT
    strftime('%Y-%m', T.Date) AS Month,
    C.Category_Name,
    ROUND(SUM(T.Expense), 2) AS Total_Expense
FROM Transactions T
JOIN Categories C ON T.Category_ID = C.Category_ID
WHERE T.Date IS NOT NULL AND T.Expense > 0
GROUP BY strftime('%Y-%m', T.Date), C.Category_ID, C.Category_Name
ORDER BY Month, Total_Expense DESC;

-- QUERY: budget_vs_actual
SELECT
    B.Month,
    C.Category_Name,
    ROUND(B.Planned_Budget, 2) AS Planned_Budget,
    ROUND(COALESCE(SUM(T.Expense), 0), 2) AS Actual_Expense,
    ROUND(B.Planned_Budget - COALESCE(SUM(T.Expense), 0), 2) AS Budget_Remaining,
    ROUND(
        100.0 * COALESCE(SUM(T.Expense), 0) /
        NULLIF(B.Planned_Budget, 0), 2
    ) AS Budget_Used_Percent
FROM Budgets B
JOIN Categories C ON B.Category_ID = C.Category_ID
LEFT JOIN Transactions T
    ON T.Category_ID = B.Category_ID
   AND strftime('%Y-%m', T.Date) = B.Month
GROUP BY B.Budget_ID, B.Month, C.Category_Name, B.Planned_Budget
ORDER BY B.Month, C.Category_Name;

-- QUERY: budget_deviation_summary
SELECT
    Month,
    COUNT(*) AS Budgeted_Category_Count,
    SUM(CASE WHEN Actual_Expense > Planned_Budget THEN 1 ELSE 0 END) AS Over_Budget_Categories,
    ROUND(SUM(Planned_Budget), 2) AS Total_Planned_Budget,
    ROUND(SUM(Actual_Expense), 2) AS Total_Actual_Expense,
    ROUND(SUM(Actual_Expense) - SUM(Planned_Budget), 2) AS Total_Deviation,
    ROUND(
        100.0 * (SUM(Actual_Expense) - SUM(Planned_Budget)) /
        NULLIF(SUM(Planned_Budget), 0), 2
    ) AS Deviation_Percent
FROM (
    SELECT
        B.Budget_ID, B.Month, B.Planned_Budget,
        COALESCE(SUM(T.Expense), 0) AS Actual_Expense
    FROM Budgets B
    LEFT JOIN Transactions T
        ON T.Category_ID = B.Category_ID
       AND strftime('%Y-%m', T.Date) = B.Month
    GROUP BY B.Budget_ID, B.Month, B.Planned_Budget
)
GROUP BY Month
ORDER BY Month;

-- QUERY: payment_method_analysis
SELECT
    COALESCE(Payment_Method, 'Unknown') AS Payment_Method,
    ROUND(SUM(Expense), 2) AS Total_Expense,
    COUNT(*) AS Transaction_Count,
    ROUND(100.0 * SUM(Expense) / NULLIF(
        (SELECT SUM(Expense) FROM Transactions), 0
    ), 2) AS Expense_Share_Percent
FROM Transactions
WHERE Expense > 0
GROUP BY COALESCE(Payment_Method, 'Unknown')
ORDER BY Total_Expense DESC;

-- QUERY: highest_expense_transactions
SELECT
    T.Transaction_ID,
    T.Date,
    T.Description,
    C.Category_Name,
    T.Payment_Method,
    ROUND(T.Expense, 2) AS Expense
FROM Transactions T
LEFT JOIN Categories C ON T.Category_ID = C.Category_ID
WHERE T.Expense > 0
ORDER BY T.Expense DESC
LIMIT 20;

-- QUERY: recurring_expense_candidates
SELECT
    C.Category_Name,
    LOWER(TRIM(T.Description)) AS Expense_Description,
    COUNT(DISTINCT strftime('%Y-%m', T.Date)) AS Months_Appeared,
    COUNT(*) AS Transaction_Count,
    ROUND(SUM(T.Expense), 2) AS Total_Spent,
    ROUND(AVG(T.Expense), 2) AS Average_Transaction,
    ROUND(SUM(T.Expense) / NULLIF(COUNT(DISTINCT strftime('%Y-%m', T.Date)), 0), 2)
        AS Average_Per_Appearing_Month
FROM Transactions T
JOIN Categories C ON T.Category_ID = C.Category_ID
WHERE T.Expense > 0
  AND T.Date IS NOT NULL
  AND TRIM(COALESCE(T.Description, '')) <> ''
GROUP BY C.Category_ID, LOWER(TRIM(T.Description))
HAVING COUNT(DISTINCT strftime('%Y-%m', T.Date)) >= 3
ORDER BY Months_Appeared DESC, Total_Spent DESC;

-- QUERY: monthly_spending_fluctuation
WITH MonthlyCategory AS (
    SELECT
        strftime('%Y-%m', T.Date) AS Month,
        C.Category_Name,
        SUM(T.Expense) AS Monthly_Expense
    FROM Transactions T
    JOIN Categories C ON T.Category_ID = C.Category_ID
    WHERE T.Date IS NOT NULL AND T.Expense > 0
    GROUP BY strftime('%Y-%m', T.Date), C.Category_ID, C.Category_Name
),
WithPrevious AS (
    SELECT
        Month,
        Category_Name,
        Monthly_Expense,
        LAG(Monthly_Expense) OVER (
            PARTITION BY Category_Name ORDER BY Month
        ) AS Previous_Month_Expense
    FROM MonthlyCategory
)
SELECT
    Month,
    Category_Name,
    ROUND(Monthly_Expense, 2) AS Monthly_Expense,
    ROUND(Previous_Month_Expense, 2) AS Previous_Month_Expense,
    ROUND(Monthly_Expense - Previous_Month_Expense, 2) AS Change_Amount,
    ROUND(
        100.0 * (Monthly_Expense - Previous_Month_Expense) /
        NULLIF(Previous_Month_Expense, 0), 2
    ) AS Change_Percent
FROM WithPrevious
WHERE Previous_Month_Expense IS NOT NULL
ORDER BY Month, ABS(Monthly_Expense - Previous_Month_Expense) DESC;

-- QUERY: savings_opportunity_by_category
SELECT
    C.Category_Name,
    ROUND(SUM(T.Expense), 2) AS Total_Expense,
    COUNT(*) AS Transaction_Count,
    ROUND(AVG(T.Expense), 2) AS Average_Expense,
    ROUND(MAX(T.Expense), 2) AS Highest_Expense
FROM Transactions T
JOIN Categories C ON T.Category_ID = C.Category_ID
WHERE T.Expense > 0
GROUP BY C.Category_ID, C.Category_Name
ORDER BY Total_Expense DESC;
