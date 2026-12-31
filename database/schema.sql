-- FinTrack SQLite Database Schema
-- Normalized 3NF schema with primary keys, foreign keys, CHECK constraints, and indexes.

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT    NOT NULL CHECK (length(trim(name)) >= 2),
    email         TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT    NOT NULL,
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS transactions (
    transaction_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id            INTEGER NOT NULL,
    date               TEXT    NOT NULL CHECK (date GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]'),
    description        TEXT    NOT NULL CHECK (length(trim(description)) >= 2),
    amount             REAL    NOT NULL CHECK (amount > 0),
    transaction_type   TEXT    NOT NULL CHECK (transaction_type IN ('Income', 'Expense')),
    category           TEXT    NOT NULL CHECK (length(trim(category)) >= 1),
    payment_method     TEXT    NOT NULL CHECK (payment_method IN ('UPI', 'Cash', 'Debit Card', 'Credit Card', 'Bank Transfer')),
    merchant           TEXT    NOT NULL DEFAULT '',
    is_anomaly_flagged INTEGER NOT NULL DEFAULT 0 CHECK (is_anomaly_flagged IN (0, 1)),
    created_at         TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at         TEXT    NOT NULL DEFAULT (datetime('now')),
    FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS budgets (
    budget_id     INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL,
    category      TEXT    NOT NULL CHECK (length(trim(category)) >= 1),
    monthly_limit REAL    NOT NULL CHECK (monthly_limit > 0),
    month         INTEGER NOT NULL CHECK (month BETWEEN 1 AND 12),
    year          INTEGER NOT NULL CHECK (year BETWEEN 2000 AND 2100),
    created_at    TEXT    NOT NULL DEFAULT (datetime('now')),
    updated_at    TEXT    NOT NULL DEFAULT (datetime('now')),
    UNIQUE (user_id, category, month, year),
    FOREIGN KEY (user_id) REFERENCES users (user_id) ON DELETE CASCADE
);

-- Indexes for fast user-isolated filtering and analytical aggregations
CREATE INDEX IF NOT EXISTS idx_transactions_user_date
    ON transactions (user_id, date DESC);

CREATE INDEX IF NOT EXISTS idx_transactions_user_type_cat
    ON transactions (user_id, transaction_type, category);

CREATE INDEX IF NOT EXISTS idx_transactions_user_payment
    ON transactions (user_id, payment_method);

CREATE INDEX IF NOT EXISTS idx_budgets_user_period
    ON budgets (user_id, year, month);
