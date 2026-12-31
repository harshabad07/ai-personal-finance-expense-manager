"""Application-wide constants for FinTrack."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
ASSETS_DIR = BASE_DIR / "assets"
DB_PATH = DATA_DIR / "fintrack.db"
SCHEMA_PATH = BASE_DIR / "database" / "schema.sql"
DATASET_PATH = DATA_DIR / "transactions.csv"

APP_NAME = "FinTrack"
APP_TAGLINE = "AI-Powered Personal Finance & Expense Management System"
CURRENCY_SYMBOL = "₹"

EXPENSE_CATEGORIES = [
    "Food and Dining",
    "Shopping",
    "Transportation",
    "Healthcare",
    "Education",
    "Entertainment",
    "Bills and Utilities",
    "Rent",
    "Groceries",
    "Travel",
    "Investments",
    "Other",
]

INCOME_CATEGORIES = [
    "Salary",
    "Freelance",
    "Bonus",
    "Dividends",
    "Refund",
    "Rental Income",
    "Other Income",
]

ALL_CATEGORIES = EXPENSE_CATEGORIES + INCOME_CATEGORIES
BUDGET_OVERALL_KEY = "Overall"

PAYMENT_METHODS = [
    "UPI",
    "Cash",
    "Debit Card",
    "Credit Card",
    "Bank Transfer",
]

TRANSACTION_TYPES = ["Expense", "Income"]

# Brand palette: Navy Blue + Emerald Green on Clean White
COLORS = {
    "navy": "#0F2B46",
    "navy_light": "#1D466E",
    "emerald": "#0E9F6E",
    "emerald_light": "#E6F7F1",
    "teal": "#0D9488",
    "amber": "#D97706",
    "amber_light": "#FEF3C7",
    "crimson": "#DC2626",
    "crimson_light": "#FEE2E2",
    "slate": "#475569",
    "muted": "#64748B",
    "border": "#E2E8F0",
    "bg_soft": "#F4F7FA",
    "white": "#FFFFFF",
}

CATEGORY_PALETTE = [
    "#0F2B46",
    "#0E9F6E",
    "#1D466E",
    "#14B8A6",
    "#3B82F6",
    "#6366F1",
    "#F59E0B",
    "#EF4444",
    "#8B5CF6",
    "#06B6D4",
    "#10B981",
    "#64748B",
]

MONTH_NAMES = [
    "",
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
]

DEMO_USER_EMAIL = "demo@fintrack.in"
DEMO_USER_PASSWORD = "DemoUser@2026"
DEMO_USER_NAME = "Aarav Sharma (Demo)"
