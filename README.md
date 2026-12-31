# FinTrack — AI-Powered Personal Finance & Expense Management System

[![Python](https://img.shields.io/badge/Python-3.10%2B-0F2B46?logo=python&logoColor=white)](https://www.python.org/)
[![SQL](https://img.shields.io/badge/SQL-SQLite%20%2F%20MySQL%20Ready-0E9F6E?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![scikit-learn](https://img.shields.io/badge/ML-scikit--learn-F7931E?logo=scikit-learn&logoColor=white)](https://scikit-learn.org/)
[![Streamlit](https://img.shields.io/badge/App-Streamlit-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**FinTrack** is my personal finance and expense analysis project built during my final year of **B.Tech in Information Technology**. It helps users record income and expenses in Indian Rupees (`₹`), automatically categorize spending using **NLP and Machine Learning**, detect unusual transactions, track monthly budgets, and analyze financial patterns using **SQL, pandas, NumPy, Matplotlib, Seaborn, and interactive charts**.

> **Dataset Note:** All records in `data/transactions.csv` (`7,487` Indian financial transactions) are **synthetically generated** using Python (`data/generate_dataset.py`) for learning and project demonstration. They do not represent real bank customers.

---

## Skills Used (Aligned with My Background)

| Area | Tools & Concepts Used in FinTrack |
|---|---|
| **Programming** | Python, SQL |
| **Data Analysis** | pandas, NumPy, Exploratory Data Analysis (EDA), feature engineering, Excel-ready CSV export |
| **Data Visualization** | Matplotlib, Seaborn, Plotly (interactive charts; CSV exports can also be loaded into Power BI / Tableau) |
| **Machine Learning** | Classification (Logistic Regression, Multinomial Naive Bayes, Random Forest), NLP (TF-IDF), Anomaly Detection (Isolation Forest), Regression & Time-Series Forecasting, scikit-learn |
| **Databases** | SQLite (normalized schema, primary/foreign keys, `JOIN`, `GROUP BY`, `HAVING`, `CASE`, CTEs, window functions — standard SQL easily portable to **MySQL**) |
| **Tools** | Git, GitHub, Jupyter Notebook, VS Code, Streamlit, pytest |

---

## Project Features (10 Pages)

1. **Login & Registration (`app.py`)** — Sign up, sign in with salted PBKDF2 password hashing, or click **Launch Demo Dashboard**.
2. **Overview Dashboard** — KPI cards (Income, Expenses, Net Savings, Savings Rate), filters, monthly bar chart, category donut chart, spending & savings trends, daily heatmap, budget progress bars, dynamic insights, and unusual spending alerts.
3. **Transactions** — Search, filter, edit, delete, upload CSV (with validation + optional AI auto-categorization), and export CSV (opens directly in **Microsoft Excel** / Power BI / Tableau).
4. **Add Transaction** — Add income/expenses with live AI category suggestion and confidence scores.
5. **Budget Planner** — Set monthly Overall & category limits, copy last month's budgets, and get automatic alerts at **80% (Warning)** and **>100% (Exceeded)**.
6. **AI Expense Categorization** — Test any transaction description, inspect text cleaning/tokens, compare 3 classifiers, view confusion matrix, and manually correct predicted categories.
7. **Spending Analytics (SQL)** — Live SQL queries for top categories (`RANK()`), month-over-month change (`LAG()`), payment mode share (`SUM() OVER()`), recurring expenses (`HAVING`), average daily spend, highest transactions, and Seaborn boxplot.
8. **Unusual Spending Detection** — Isolation Forest highlights unusual spending patterns with plain-English explanations (explicitly framed as spending to review, **not** confirmed fraud). Handles users with fewer than 15 expenses gracefully.
9. **Expense Forecasting** — Compares Naive, 3-Month Moving Average, Linear Regression, and Ridge Regression using chronological walk-forward validation (MAE & RMSE) with uncertainty ranges. Requires at least 6 months of history.
10. **Reports & Settings** — Download full CSV or printable HTML summary report, update profile/password, load sample data, and view privacy & deployment notes.

---

## How to Use FinTrack (Quick Guide)

1. **Sign In** with the demo button (`demo@fintrack.in` / `DemoUser@2026`) or create a new account.
2. **Add or Import Data** using **Add Transaction** or **Transactions → Bulk Import CSV** (you can leave `category` blank for Expense rows and let the ML model fill it in).
3. **Set Budgets** in **Budget Planner** for the current month.
4. **Check Insights & Charts** on **Overview Dashboard** and **Spending Analytics**.
5. **Explore ML Pages** for categorization testing, unusual spending review, and monthly expense forecasts.
6. **Export Reports** as CSV (for Excel / Power BI / Tableau) or printable HTML from **Reports & Settings**.

---

## Results & Evaluation

### 1. NLP Expense Categorization (`ml/train_model.py`)
- **Data:** `7,235` Expense transactions across **12 categories** (`321` unique cleaned descriptions).
- **Text Preprocessing:** Lowercasing, punctuation & number removal, stopword filtering, and `TfidfVectorizer` (unigrams + bigrams).
- **Avoiding Data Leakage:** A standard stratified 80/20 split gave `100.00%` for all 3 models because repeated synthetic descriptions appeared in both train and test. To get an honest result on *unseen* descriptions, I evaluated with **`GroupShuffleSplit` on cleaned descriptions** (description-only input):

| Model | Accuracy | Macro Precision | Macro Recall | Macro F1 | Weighted F1 |
|---|---:|---:|---:|---:|---:|
| **Multinomial Naive Bayes** *(Selected)* | **79.26%** | **69.73%** | **59.93%** | **62.22%** | **77.21%** |
| Logistic Regression | 71.77% | 66.37% | 64.17% | 60.73% | 73.04% |
| Random Forest | 56.24% | 71.20% | 48.65% | 49.28% | 59.56% |

![Model Comparison](assets/model_comparison.png)
![Confusion Matrix](assets/confusion_matrix.png)

### 2. Unusual Spending Detection (`ml/anomaly_detection.py`)
- Uses **Isolation Forest** (`n_estimators=200`) with engineered features: `log1p(amount)`, 7-day transaction frequency, category code, leave-one-out category ratio, historical average spend, day of week, and deviation score.
- On the demo profile (`951` transactions), flags **46** potentially unusual expenses at 5% sensitivity with clear explanations.

### 3. Expense Forecasting (`ml/forecasting.py`)
- Uses chronological walk-forward validation (no future leakage) across 4 models.
- On the demo profile, **Ridge Regression** achieved the lowest validation error (**RMSE ₹8,367.60**, **MAE ₹7,128.43**).

### 4. Testing & Checks
- **pytest (`python -m pytest -v`):** **10 / 10 passed** (`tests/test_fintrack.py`) covering auth, password hashing, CRUD, user isolation, CSV validation, NLP predictions, budget alerts, anomaly detection, forecasting, and INR formatting.
- **Jupyter Notebooks:** Both `notebooks/exploratory_analysis.ipynb` and `notebooks/model_evaluation.ipynb` executed end-to-end with zero errors.
- **App Smoke Test:** All 10 Streamlit pages ran cleanly via `AppTest` with zero exceptions.

---

## Architecture & Database Design

### System Architecture
```mermaid
flowchart TB
    User["User (Web Browser)"] --> UI["Streamlit App (10 Pages)"]
    UI --> Services["services/ (auth, analytics, budget, insights)"]
    UI --> ML["ml/ (NLP, Isolation Forest, Forecasting)"]
    Services --> DB["database/db.py (Parameterized SQL)"]
    DB --> SQLite[("data/fintrack.db (SQLite)")]
    DataGen["data/generate_dataset.py"] --> CSV[("data/transactions.csv")]
    CSV --> Train["ml/train_model.py"]
    Train --> Model[("models/expense_categorizer.joblib")]
    Model --> ML
```

### Database ER Diagram
```mermaid
erDiagram
    USERS ||--o{ TRANSACTIONS : owns
    USERS ||--o{ BUDGETS : sets

    USERS {
        int user_id PK
        text name
        text email UK
        text password_hash
        text created_at
    }
    TRANSACTIONS {
        int transaction_id PK
        int user_id FK
        text date
        text description
        real amount
        text transaction_type
        text category
        text payment_method
        text merchant
        int is_anomaly_flagged
    }
    BUDGETS {
        int budget_id PK
        int user_id FK
        text category
        real monthly_limit
        int month
        int year
    }
```

### Data Flow
```mermaid
flowchart LR
    Input["Manual Entry or CSV Upload"] --> Clean["Validation + NLP Cleaning"]
    Clean --> Pred["TF-IDF + Naive Bayes"]
    Pred --> Store["SQLite (user_id isolated)"]
    Store --> SQL["SQL Analytics & Budget Alerts"]
    Store --> IF["Isolation Forest"]
    Store --> FC["Time-Series Forecasting"]
    SQL --> Charts["Dashboard Charts & Excel CSV Export"]
    IF --> Charts
    FC --> Charts
```

---

## Folder Structure

```text
FinTrack/
├── app.py                         # Login, Registration & Demo Login
├── pages/                         # 9 authenticated Streamlit pages
├── data/
│   ├── transactions.csv           # 7,487 synthetic Indian transactions
│   └── generate_dataset.py        # Reproducible generator (seed=42)
├── database/
│   ├── db.py                      # Parameterized SQLite helpers
│   ├── schema.sql                 # Tables, constraints & indexes
│   └── queries.sql                # 10 analytical SQL queries
├── ml/
│   ├── train_model.py             # Leak-free training & comparison
│   ├── categorization.py          # Text cleaning & prediction helper
│   ├── anomaly_detection.py       # Isolation Forest + explanations
│   └── forecasting.py             # Walk-forward expense forecasting
├── models/
│   ├── expense_categorizer.joblib # Saved TF-IDF + Naive Bayes pipeline
│   └── categorization_metrics.json
├── services/                      # auth, analytics, budget, insights
├── notebooks/
│   ├── exploratory_analysis.ipynb # EDA with Matplotlib & Seaborn
│   └── model_evaluation.ipynb     # Model comparison & diagnostics
├── utils/                         # constants, formatting, validators, ui
├── tests/test_fintrack.py         # 10 pytest tests
├── assets/                        # Saved evaluation charts
├── .streamlit/config.toml
├── requirements.txt
└── README.md
```

---

## How to Run Locally (Windows / VS Code)

```powershell
# 1. Clone this repository
git clone https://github.com/harshabad07/ai-personal-finance-expense-manager.git
cd ai-personal-finance-expense-manager

# 2. Create & activate a virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run unit tests (optional)
pytest -v

# 5. Start the Streamlit app
streamlit run app.py
```

**Demo login:** `demo@fintrack.in` / `DemoUser@2026` (or click **Launch Demo Dashboard**).

### Deploying on Streamlit Community Cloud
1. Go to [share.streamlit.io](https://share.streamlit.io/) and sign in with GitHub.
2. Select **Repository:** `harshabad07/ai-personal-finance-expense-manager`, **Branch:** `main`, **Main file:** `app.py`.
3. Click **Deploy**.

> **Note:** On Streamlit Community Cloud, local SQLite (`data/fintrack.db`) resets when the container sleeps or restarts. For permanent cloud storage, the same SQL schema can be moved to MySQL or PostgreSQL.

---

## What I Learned

- **Data leakage can fool you:** Naive train/test splitting gave `100%` accuracy on repeated synthetic text; switching to `GroupShuffleSplit` revealed real unseen-description performance (`79.26%`).
- **Simple models often win on small text data:** Multinomial Naive Bayes beat Random Forest on sparse TF-IDF n-grams.
- **SQL goes far beyond `SELECT *`:** Writing CTEs, `RANK()`, `LAG()`, `SUM() OVER()`, `LEFT JOIN`, and `HAVING` queries made dashboards clean and fast.
- **Feature engineering matters:** Using leave-one-out category averages prevented large outliers from hiding themselves in Isolation Forest.
- **Time-series needs chronological splits:** Random splits leak future spending; walk-forward validation gives realistic MAE/RMSE estimates.

---


**Harsh Abad** — Final-Year B.Tech IT Student, Walchand Institute of Technology, Solapur  
- GitHub: [github.com/harshabad07](https://github.com/harshabad07)
- LinkedIn: [linkedin.com/in/harshabad07](https://linkedin.com/in/harshabad07)
- Email: harshkabad07@gmail.com

Licensed under the [MIT License](LICENSE).
