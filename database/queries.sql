-- FinTrack Analytical SQL Queries Reference
-- Demonstrates JOIN, GROUP BY, ORDER BY, aggregate functions, CASE statements,
-- Common Table Expressions (CTEs), and Window Functions (LAG, RANK, SUM OVER).
-- All queries are parameterized with :user_id to enforce strict user data isolation.

-- 1. Financial Summary: Total Income, Total Expenses, Net Savings, Savings Rate
SELECT
    COALESCE(SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END), 0) AS total_income,
    COALESCE(SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END), 0) AS total_expenses,
    COALESCE(SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE -amount END), 0) AS net_savings,
    CASE
        WHEN SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END) > 0
        THEN ROUND(
            (SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE -amount END) * 100.0)
            / SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END),
            2
        )
        ELSE 0
    END AS savings_rate
FROM transactions
WHERE user_id = :user_id
  AND date BETWEEN :start_date AND :end_date;

-- 2. Monthly Savings Rate (CTE + Aggregate Functions)
WITH monthly_totals AS (
    SELECT
        strftime('%Y-%m', date) AS month,
        SUM(CASE WHEN transaction_type = 'Income' THEN amount ELSE 0 END) AS income,
        SUM(CASE WHEN transaction_type = 'Expense' THEN amount ELSE 0 END) AS expenses
    FROM transactions
    WHERE user_id = :user_id
    GROUP BY strftime('%Y-%m', date)
)
SELECT
    month,
    ROUND(income, 2) AS income,
    ROUND(expenses, 2) AS expenses,
    ROUND(income - expenses, 2) AS net_savings,
    CASE
        WHEN income > 0 THEN ROUND(((income - expenses) * 100.0) / income, 2)
        ELSE 0
    END AS savings_rate
FROM monthly_totals
ORDER BY month ASC;

-- 3. Category-wise Expenditure with Share Percentage (Window Function)
SELECT
    category,
    COUNT(*) AS tx_count,
    ROUND(SUM(amount), 2) AS total_spent,
    ROUND(AVG(amount), 2) AS avg_tx_amount,
    ROUND(SUM(amount) * 100.0 / SUM(SUM(amount)) OVER (), 2) AS share_pct
FROM transactions
WHERE user_id = :user_id
  AND transaction_type = 'Expense'
  AND date BETWEEN :start_date AND :end_date
GROUP BY category
ORDER BY total_spent DESC;

-- 4. Highest Spending Categories (RANK Window Function)
WITH cat_spend AS (
    SELECT
        category,
        SUM(amount) AS total_spent,
        COUNT(*) AS tx_count
    FROM transactions
    WHERE user_id = :user_id
      AND transaction_type = 'Expense'
      AND date BETWEEN :start_date AND :end_date
    GROUP BY category
)
SELECT
    RANK() OVER (ORDER BY total_spent DESC) AS spend_rank,
    category,
    ROUND(total_spent, 2) AS total_spent,
    tx_count
FROM cat_spend
ORDER BY spend_rank ASC
LIMIT 5;

-- 5. Average Daily Expenditure (CTE)
WITH daily_expenses AS (
    SELECT
        date,
        SUM(amount) AS day_total
    FROM transactions
    WHERE user_id = :user_id
      AND transaction_type = 'Expense'
      AND date BETWEEN :start_date AND :end_date
    GROUP BY date
)
SELECT
    ROUND(COALESCE(AVG(day_total), 0), 2) AS avg_active_day_spend,
    ROUND(COALESCE(MAX(day_total), 0), 2) AS max_day_spend,
    COUNT(*) AS active_spending_days
FROM daily_expenses;

-- 6. Month-over-Month Expense Change (CTE + LAG Window Function)
WITH monthly_exp AS (
    SELECT
        strftime('%Y-%m', date) AS month,
        SUM(amount) AS total_expense
    FROM transactions
    WHERE user_id = :user_id
      AND transaction_type = 'Expense'
    GROUP BY strftime('%Y-%m', date)
)
SELECT
    month,
    ROUND(total_expense, 2) AS current_expense,
    ROUND(LAG(total_expense) OVER (ORDER BY month), 2) AS previous_expense,
    ROUND(total_expense - LAG(total_expense) OVER (ORDER BY month), 2) AS abs_change,
    CASE
        WHEN LAG(total_expense) OVER (ORDER BY month) > 0
        THEN ROUND(
            (total_expense - LAG(total_expense) OVER (ORDER BY month)) * 100.0
            / LAG(total_expense) OVER (ORDER BY month),
            2
        )
        ELSE NULL
    END AS mom_pct_change
FROM monthly_exp
ORDER BY month ASC;

-- 7. Budget Utilization (LEFT JOIN between budgets and aggregated transactions + CASE status)
WITH month_spend AS (
    SELECT
        category,
        SUM(amount) AS actual_spent
    FROM transactions
    WHERE user_id = :user_id
      AND transaction_type = 'Expense'
      AND CAST(strftime('%m', date) AS INTEGER) = :month
      AND CAST(strftime('%Y', date) AS INTEGER) = :year
    GROUP BY category
),
overall_spend AS (
    SELECT COALESCE(SUM(actual_spent), 0) AS total_spent
    FROM month_spend
)
SELECT
    b.budget_id,
    b.category,
    ROUND(b.monthly_limit, 2) AS monthly_limit,
    ROUND(
        CASE
            WHEN b.category = 'Overall' THEN os.total_spent
            ELSE COALESCE(ms.actual_spent, 0)
        END,
        2
    ) AS actual_spent,
    ROUND(
        b.monthly_limit - CASE
            WHEN b.category = 'Overall' THEN os.total_spent
            ELSE COALESCE(ms.actual_spent, 0)
        END,
        2
    ) AS remaining,
    ROUND(
        CASE
            WHEN b.monthly_limit > 0 THEN
                (CASE WHEN b.category = 'Overall' THEN os.total_spent ELSE COALESCE(ms.actual_spent, 0) END * 100.0)
                / b.monthly_limit
            ELSE 0
        END,
        2
    ) AS utilization_pct,
    CASE
        WHEN (CASE WHEN b.category = 'Overall' THEN os.total_spent ELSE COALESCE(ms.actual_spent, 0) END) > b.monthly_limit
            THEN 'Exceeded'
        WHEN (CASE WHEN b.category = 'Overall' THEN os.total_spent ELSE COALESCE(ms.actual_spent, 0) END) >= b.monthly_limit * 0.80
            THEN 'Warning'
        ELSE 'On Track'
    END AS status
FROM budgets b
CROSS JOIN overall_spend os
LEFT JOIN month_spend ms
    ON b.category = ms.category
WHERE b.user_id = :user_id
  AND b.month = :month
  AND b.year = :year
ORDER BY
    CASE WHEN b.category = 'Overall' THEN 0 ELSE 1 END,
    utilization_pct DESC;

-- 8. Recurring Expenses Detection (GROUP BY + HAVING across distinct months)
SELECT
    CASE WHEN trim(merchant) <> '' THEN merchant ELSE description END AS merchant_or_desc,
    category,
    payment_method,
    COUNT(DISTINCT strftime('%Y-%m', date)) AS months_seen,
    COUNT(*) AS occurrences,
    ROUND(AVG(amount), 2) AS avg_amount,
    ROUND(MIN(amount), 2) AS min_amount,
    ROUND(MAX(amount), 2) AS max_amount
FROM transactions
WHERE user_id = :user_id
  AND transaction_type = 'Expense'
GROUP BY LOWER(CASE WHEN trim(merchant) <> '' THEN merchant ELSE description END), category
HAVING COUNT(DISTINCT strftime('%Y-%m', date)) >= 2
   AND (MAX(amount) - MIN(amount)) <= (AVG(amount) * 0.25)
ORDER BY months_seen DESC, avg_amount DESC
LIMIT 15;

-- 9. Highest-Value Transactions (ORDER BY + LIMIT)
SELECT
    transaction_id,
    date,
    description,
    merchant,
    category,
    payment_method,
    ROUND(amount, 2) AS amount
FROM transactions
WHERE user_id = :user_id
  AND transaction_type = 'Expense'
  AND date BETWEEN :start_date AND :end_date
ORDER BY amount DESC, date DESC
LIMIT 10;

-- 10. Payment Method Breakdown with Window Function Share
SELECT
    payment_method,
    COUNT(*) AS tx_count,
    ROUND(SUM(amount), 2) AS total_spent,
    ROUND(AVG(amount), 2) AS avg_amount,
    ROUND(SUM(amount) * 100.0 / SUM(SUM(amount)) OVER (), 2) AS share_pct
FROM transactions
WHERE user_id = :user_id
  AND transaction_type = 'Expense'
  AND date BETWEEN :start_date AND :end_date
GROUP BY payment_method
ORDER BY total_spent DESC;
