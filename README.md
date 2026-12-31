# FinTrack — AI-Powered Personal Finance & Expense Management System

[![Python](https://img.shields.io/badge/Python-3.10%2B-0F2B46?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.38%2B-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![SQLite](https://img.shields.io/badge/Database-SQLite%203-0E9F6E?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Scikit-learn](https://img.shields.io/badge/ML-Scikit--learn-F7931E?logo=scikit-learn&logoColor=white)](https://scikit-learn.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

**FinTrack** is a complete, portfolio-ready personal finance management and expense analytics platform built with **100% free and open-source technologies** (zero paid APIs, subscriptions, or external AI services). Designed for Indian users (INR `₹` default currency), it combines secure multi-user authentication, SQLite-backed SQL analytics, NLP expense categorization, Isolation Forest anomaly detection, budget tracking, dynamic rule-based financial insights, and time-based monthly expense forecasting.

> **Synthetic Data Disclosure:** The bundled dataset (`data/transactions.csv`) contains **7,487 synthetically generated Indian financial transactions** created purely for educational, analytical, and machine learning demonstration purposes. It does **not** represent real customers or actual banking/UPI statements.

---

## Core Modules & Pages

| # | Page / Module | Capabilities |
|---|---|---|
| 1 | **Login & Registration** (`app.py`) | Secure PBKDF2-HMAC-SHA256 authentication, session management, one-click demo login |
| 2 | **Overview Dashboard** (`pages/1_Overview_Dashboard.py`) | KPI cards, date/type/category/mode filters, Plotly Income vs Expense, donut, spending & savings trends, daily heatmap, budget bars, dynamic insights & anomaly alerts |
| 3 | **Transactions** (`pages/2_Transactions.py`) | Search, filter, edit, delete, CSV upload with validation & AI auto-categorization, filtered CSV export |
| 4 | **Add Transaction** (`pages/3_Add_Transaction.py`) | Single transaction entry with live NLP category prediction, confidence score & top-3 probabilities |
| 5 | **Budget Planner** (`pages/4_Budget_Planner.py`) | Monthly overall & category limits, copy previous month, actual vs planned bar chart, 80% warning & >100% exceeded alerts |
| 6 | **AI Expense Categorization** (`pages/5_AI_Categorization.py`) | NLP token cleaner playground, 3-model benchmark, confusion matrix, bulk comparison & manual overrides |
| 7 | **Spending Analytics** (`pages/6_Spending_Analytics.py`) | Live SQL analytics using `JOIN`, `GROUP BY`, `HAVING`, `CASE`, CTEs, `RANK()`, `LAG()`, `SUM() OVER()`, Seaborn boxplot & SQL viewer |
| 8 | **Unusual Spending Detection** (`pages/7_Unusual_Spending.py`) | Isolation Forest behavioral anomaly detection with plain-English explanations (explicitly framed as unusual patterns, **not** confirmed fraud) |
| 9 | **Expense Forecasting** (`pages/8_Expense_Forecasting.py`) | Chronological walk-forward validation comparing Naive, 3-Month Moving Avg, Linear & Ridge Regression with uncertainty bands |
| 10 | **Reports & Settings** (`pages/9_Reports_and_Settings.py`) | Full CSV & printable HTML executive report exports, profile/password updates, sample loader, privacy & SQLite cloud persistence notes |

---

## Verified Machine Learning Results

### 1. NLP Expense Categorization (`ml/train_model.py`)
- **Dataset:** 7,235 Expense transactions across **12 categories** (`321` unique cleaned descriptions).
- **Leakage Prevention:** Primary model selection uses **`GroupShuffleSplit` on cleaned transaction descriptions** (description-only input) so **zero identical descriptions** appear in both train and test sets.

| Model | Accuracy | Macro Precision | Macro Recall | Macro F1 | Weighted F1 |
|---|---:|---:|---:|---:|---:|
| **Multinomial Naive Bayes** *(Selected)* | **79.26%** | **69.73%** | **59.93%** | **62.22%** | **77.21%** |
| Logistic Regression | 71.77% | 66.37% | 64.17% | 60.73% | 73.04% |
| Random Forest | 56.24% | 71.20% | 48.65% | 49.28% | 59.56% |

> **Why leak-free splitting matters:** On a naive stratified 80/20 split (where duplicate synthetic descriptions appear in both train and test), all three models achieve `100.00%` accuracy due to string overlap. `GroupShuffleSplit` exposes genuine generalization to *unseen* descriptions.

![Model Comparison](assets/model_comparison.png)
![Confusion Matrix](assets/confusion_matrix.png)

### 2. Unusual Spending Detection (`ml/anomaly_detection.py`)
- Algorithm: **Isolation Forest** (`n_estimators=200`, configurable contamination 1%–15%).
- Features: `log1p(amount)`, 7-day rolling spending frequency, category code, leave-one-out category average ratio, historical average spend, day of week, and robust deviation from category pattern.
- Demo user check (`951` transactions): flagged **46** potentially unusual expenses at 5% sensitivity with plain-English explanations.
- Gracefully disables analysis when fewer than **15** expense transactions exist.

### 3. Expense Forecasting (`ml/forecasting.py`)
- Compares **Naive (Last Month)**, **3-Month Moving Avg**, **Linear Regression**, and **Ridge Regression** (with cyclical `sin`/`cos` month seasonality) using **chronological walk-forward validation**.
- Demo user evaluation: **Ridge Regression** selected with **RMSE ₹8,367.60** and **MAE ₹7,128.43**; displays uncertainty bands and disables forecasting when fewer than **6** months of expense history exist.

---

## Architecture & Diagrams

### System Architecture Diagram
```mermaid
flowchart TB
    User["End User (Web Browser)"] --> UI["Streamlit Multi-Page UI (10 Pages)"]
    UI --> Auth["services/authentication.py (PBKDF2-SHA256)"]
    UI --> Analytics["services/analytics.py (SQL CTEs and Windows)"]
    UI --> Budget["services/budget.py (SQL JOIN and Alerts)"]
    UI --> Insights["services/insights.py (Dynamic Rules)"]
    UI --> ML["ml/ Package (TF-IDF, Isolation Forest, Regression)"]

    Auth --> DB["database/db.py (Parameterized SQLite3)"]
    Analytics --> DB
    Budget --> DB
    Insights --> Analytics
    Insights --> Budget
    DB --> SQLite[("data/fintrack.db")]

    Train["ml/train_model.py"] --> Models[("models/expense_categorizer.joblib")]
    DataGen["data/generate_dataset.py"] --> CSV[("data/transactions.csv")]
    CSV --> Train
    CSV --> Auth
    Models --> ML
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
        text created_at
        text updated_at
    }

    BUDGETS {
        int budget_id PK
        int user_id FK
        text category
        real monthly_limit
        int month
        int year
        text created_at
        text updated_at
    }
```

### Data Flow Diagram
```mermaid
flowchart LR
    Input["Manual Entry or CSV Upload"] --> Validate["utils/validators.py"]
    Validate --> NLP["ml/categorization.py (TF-IDF + MNB)"]
    NLP --> Persist["SQLite (user_id isolated)"]
    Persist --> SQL["SQL Analytics and Budget JOINs"]
    Persist --> Anom["Isolation Forest Scoring"]
    Persist --> Fore["Walk-Forward Forecasting"]
    SQL --> Dash["Plotly / Seaborn Dashboards and Reports"]
    Anom --> Dash
    Fore --> Dash
```

---

## Project Folder Structure

```text
FinTrack/
├── app.py                              # Entry point: Login, Registration & Demo Login
├── pages/
│   ├── 1_Overview_Dashboard.py
│   ├── 2_Transactions.py
│   ├── 3_Add_Transaction.py
│   ├── 4_Budget_Planner.py
│   ├── 5_AI_Categorization.py
│   ├── 6_Spending_Analytics.py
│   ├── 7_Unusual_Spending.py
│   ├── 8_Expense_Forecasting.py
│   └── 9_Reports_and_Settings.py
├── data/
│   ├── transactions.csv                # 7,487 synthetic Indian transactions
│   └── generate_dataset.py             # Reproducible generator (seed=42)
├── database/
│   ├── db.py                           # Parameterized SQLite CRUD layer
│   ├── schema.sql                      # Normalized schema + constraints + indexes
│   └── queries.sql                     # 10 analytical SQL queries reference
├── ml/
│   ├── train_model.py                  # Leak-free training, comparison & artifact export
│   ├── categorization.py               # NLP preprocessing & inference pipeline
│   ├── anomaly_detection.py            # Isolation Forest + explanations
│   └── forecasting.py                  # Time-based forecasting + uncertainty bands
├── models/
│   ├── expense_categorizer.joblib      # Best TF-IDF + Multinomial Naive Bayes pipeline
│   └── categorization_metrics.json     # Full evaluation metrics & confusion matrices
├── services/
│   ├── authentication.py               # Salted PBKDF2-HMAC-SHA256 & demo seeding
│   ├── analytics.py                    # SQL analytics service
│   ├── budget.py                       # Budget tracking & alert service
│   └── insights.py                     # Dynamic personalized insight generator
├── notebooks/
│   ├── exploratory_analysis.ipynb      # Executed EDA notebook
│   └── model_evaluation.ipynb          # Executed model evaluation notebook
├── utils/
│   ├── constants.py
│   ├── formatting.py                   # Indian numbering (₹1,23,456) helpers
│   ├── validators.py                   # Input & CSV validation
│   └── ui.py                           # Fintech theme, KPI cards, sidebar & auth guard
├── tests/
│   └── test_fintrack.py                # 10 comprehensive pytest unit/integration tests
├── assets/
│   ├── model_comparison.png
│   └── confusion_matrix.png
├── .streamlit/
│   └── config.toml
├── requirements.txt
├── .gitignore
├── LICENSE
└── README.md
```

---

## Local Setup & Launch (Windows / VS Code)

```powershell
# 1. Clone the repository
git clone https://github.com/harshabad07/ai-personal-finance-expense-manager.git
cd ai-personal-finance-expense-manager

# 2. Create & activate a virtual environment (recommended)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. (Optional) Regenerate synthetic dataset & retrain ML models
python data/generate_dataset.py
python -m ml.train_model

# 5. Run automated tests
pytest -v

# 6. Launch FinTrack
streamlit run app.py
```

**Demo Account Credentials** *(pre-seeded automatically on first launch with synthetic data)*:
- **Email:** `demo@fintrack.in`
- **Password:** `DemoUser@2026`

*(Or click **Launch Demo Dashboard** directly on the sign-in screen.)*

---

## Verified Test & Runtime Results

- **Pytest (`python -m pytest -v`):** **10 / 10 passed** in `5.06s` covering salted PBKDF2 hashing, registration/login/duplicate checks, transaction CRUD & user isolation, CSV validation, NLP cleaning & predictions, budget utilization (`80%` warning & `>100%` exceeded), savings calculations, Isolation Forest anomaly detection & insufficient-data guards, time-based forecasting, and INR formatting.
- **Streamlit Multipage Smoke Test (`AppTest`):** **10 / 10 pages passed** (`app.py` unauthenticated + authenticated + all 9 inner pages) with **zero exceptions**.
- **Jupyter Notebooks (`nbconvert --execute`):** Both `exploratory_analysis.ipynb` and `model_evaluation.ipynb` executed end-to-end with **zero errors**.

---

## Deployment on Streamlit Community Cloud

1. Push your project to GitHub:
   ```powershell
   git add .
   git commit -m "Build complete FinTrack application"
   git push origin main
   ```
2. Visit [share.streamlit.io](https://share.streamlit.io/) and sign in with GitHub.
3. Click **New app**, select:
   - **Repository:** `harshabad07/ai-personal-finance-expense-manager`
   - **Branch:** `main`
   - **Main file path:** `app.py`
4. Click **Deploy**.

> **Important SQLite Persistence Limitation:** Streamlit Community Cloud runs inside an **ephemeral container**. Any newly registered users, uploaded transactions, or edited budgets saved to `data/fintrack.db` may be reset when the container sleeps, restarts, or redeploys. For persistent multi-user production hosting, migrate `database/db.py` to a managed free-tier PostgreSQL database (such as Supabase or Neon) configured through `st.secrets`.

---

## Project Explanation (For HR & Technical Interviews)

- **30-Second HR Pitch:** *"FinTrack is an end-to-end AI personal finance platform I built using Python, Streamlit, SQLite, and Scikit-learn. It helps users track income and expenses in INR, automatically classifies transactions with NLP, flags unusual spending spikes with plain-English explanations, tracks monthly budgets with alerts, and forecasts future expenses—all completely free, open-source, and privacy-first."*
- **Technical Deep Dive:** Highlight three engineering strengths:
  1. **Leak-free NLP evaluation:** Preventing synthetic duplicate leakage via `GroupShuffleSplit` on cleaned descriptions dropped inflated `100%` scores to an honest `79.26%` unseen-description accuracy with Multinomial Naive Bayes selected via macro F1.
  2. **Production SQLite design:** 3NF schema with `PRAGMA foreign_keys = ON`, CHECK constraints, composite indexes, parameterized queries, and strict `user_id` isolation across every query (using CTEs, `RANK()`, `LAG()`, `SUM() OVER()`, `LEFT JOIN`, and `HAVING`).
  3. **Responsible AI & UX:** Framing Isolation Forest flags as *unusual spending requiring review* (never confirmed fraud), handling cold-start users gracefully, and using chronological walk-forward validation for forecasting.

---

## 20 Interview Questions & Answers

1. **Why did you choose SQLite over CSV files for storage?**
   SQLite provides ACID transactions, foreign keys, CHECK constraints, indexing, and expressive analytical SQL (CTEs, window functions) without requiring an external database server.
2. **How do you prevent SQL injection in FinTrack?**
   Every SQL query in `database/db.py`, `services/analytics.py`, and `services/budget.py` uses parameterized `?` placeholders—user input is never interpolated into SQL strings.
3. **How do you enforce multi-user data isolation?**
   Every read, update, delete, budget lookup, and ML calculation filters explicitly by the authenticated session's `user_id` (verified in `test_transaction_crud_and_user_isolation`).
4. **How are passwords stored securely?**
   Using PBKDF2-HMAC-SHA256 with a cryptographically random 16-byte salt per password, 310,000 iterations, and constant-time comparison via `hmac.compare_digest`.
5. **Why did you use TF-IDF instead of a large transformer or paid LLM API?**
   TF-IDF with unigrams/bigrams runs locally in milliseconds, requires zero API costs or external network calls, works seamlessly on Streamlit Community Cloud, and produces interpretable predictions ideal for short transaction narratives.
6. **What text preprocessing steps do you apply?**
   Lowercasing, removing non-alphanumeric punctuation, stripping numeric-only tokens (receipt/TXN IDs), removing domain-safe stopwords (`via`, `rs`, `inr`, `upi`), and collapsing whitespace.
7. **How did you prevent data leakage during model evaluation?**
   By grouping records on cleaned description text using `GroupShuffleSplit` and evaluating on description-only inputs, ensuring zero identical descriptions exist in both train and test sets.
8. **Why did Multinomial Naive Bayes beat Random Forest on unseen descriptions?**
   With sparse high-dimensional TF-IDF n-grams and only ~240 unique training descriptions, Multinomial Naive Bayes excels due to strong probabilistic regularization, whereas deep tree splits overfit exact training n-grams.
9. **Why did you report Macro F1 in addition to Accuracy?**
   Expense categories are imbalanced (e.g., `Food and Dining` has 1,551 rows vs `Travel` with 88). Macro F1 weights every category equally so rare categories matter just as much as frequent ones.
10. **What does `joblib.dump(pipeline)` save?**
    The complete fitted scikit-learn `Pipeline`, combining both the `TfidfVectorizer` (vocabulary, IDF weights, preprocessor reference) and the trained classifier in one portable artifact.
11. **Why use Isolation Forest for unusual spending detection?**
    It is unsupervised (doesn't need labeled fraud data), handles skewed non-Gaussian spending distributions well, and isolates extreme points with short average tree path lengths.
12. **Why do you compute leave-one-out category averages in anomaly detection?**
    Without leave-one-out, a massive outlier (e.g., ₹85,000 electronics purchase) inflates its own category average and masks its deviation ratio.
13. **Why shouldn't an anomaly detector label transactions as "confirmed fraud"?**
    Legitimate one-off events (laptop purchase, medical emergency, annual flight) also trigger high anomaly scores; calling them fraud produces false alarms and damages user trust.
14. **How do you handle cold-start users with very few transactions?**
    Anomaly detection requires at least 15 expenses and forecasting requires at least 6 months of history; below those thresholds, clear empty/guidance states are shown instead of unreliable outputs.
15. **Why is random train/test splitting wrong for expense forecasting?**
    Time series data has temporal order and autocorrelation. Random splitting leaks future months into the training set; FinTrack uses chronological walk-forward validation instead.
16. **What is the difference between MAE and RMSE?**
    MAE measures average absolute rupee error linearly, while RMSE penalizes large errors more heavily due to squaring—making RMSE useful for guarding against big budget misses.
17. **Give examples of advanced SQL concepts used in FinTrack.**
    CTEs (`WITH monthly_totals AS ...`), `RANK() OVER (ORDER BY total_spent DESC)`, `LAG()` for month-over-month expense deltas, `SUM() OVER ()` for percentage shares, `LEFT JOIN` + `CROSS JOIN` for budgets, `CASE` status labels, and `HAVING` for recurring expense detection.
18. **How does the app detect recurring expenses?**
    By grouping expense rows by normalized merchant/description and category, requiring appearance in at least 2 distinct months (`COUNT(DISTINCT strftime('%Y-%m', date)) >= 2`) with amount variation within 25% of the average.
19. **What happens if a user uploads a CSV with missing categories?**
    `validate_csv_dataframe()` flags those Expense rows with `needs_ai_category=True`, and the import workflow runs batch TF-IDF + Naive Bayes predictions automatically before inserting into SQLite.
20. **What is the key limitation of deploying SQLite on Streamlit Community Cloud, and how would you solve it in production?**
    The container filesystem is ephemeral, so runtime writes to `data/fintrack.db` reset on sleep/redeploy. In production, swap `database/db.py` to a managed PostgreSQL database (Supabase/Neon) using `st.secrets`.

---

## ATS-Friendly Resume Bullet Points

- Built **FinTrack**, a full-stack personal finance web application in **Python, Streamlit, and SQLite** featuring salted **PBKDF2-HMAC-SHA256** authentication, strict user-level data isolation, CSV import/export, INR formatting, and 10 interactive dashboard pages validated by **10/10 passing pytest tests**.
- Engineered a leak-free **NLP expense categorization pipeline** (TF-IDF + **Multinomial Naive Bayes**, Logistic Regression, Random Forest) across **7,235 synthetic transactions and 12 categories**, selecting Multinomial Naive Bayes via **GroupShuffleSplit** unseen-description evaluation (**79.26% accuracy, 62.22% macro F1, 77.21% weighted F1**).
- Implemented **Isolation Forest** anomaly detection with plain-English explanations, SQL analytics powered by **CTEs and window functions (`RANK`, `LAG`, `SUM OVER`)**, dynamic rule-based financial insights, and walk-forward monthly expense forecasting (**Ridge Regression, RMSE ₹8,367.60**).

---

## License

This project is licensed under the [MIT License](LICENSE).
