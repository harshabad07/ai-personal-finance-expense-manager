<div align="center">

# FinTrack

### AI-Powered Personal Finance & Expense Management System

*Track income and expenses in INR (₹), auto-categorize transactions with NLP, spot unusual spending, manage monthly budgets, and analyze financial trends with SQL & interactive dashboards.*

<br/>

[![Python](https://img.shields.io/badge/Python-3.10%2B-0F2B46?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![SQLite](https://img.shields.io/badge/SQL-SQLite%203-0E9F6E?style=for-the-badge&logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![scikit-learn](https://img.shields.io/badge/ML-scikit--learn-F7931E?style=for-the-badge&logo=scikit-learn&logoColor=white)](https://scikit-learn.org/)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://streamlit.io/)
[![Tests](https://img.shields.io/badge/pytest-10%2F10%20passed-0E9F6E?style=for-the-badge&logo=pytest&logoColor=white)](tests/test_fintrack.py)
[![License: MIT](https://img.shields.io/badge/License-MIT-1D466E?style=for-the-badge)](LICENSE)

<br/>

[**Overview**](#-overview) · [**Features**](#-key-features) · [**ML Results**](#-machine-learning--evaluation) · [**Architecture**](#-architecture--database-design) · [**Run Locally**](#-installation--local-setup) · [**Deploy**](#-deployment-streamlit-community-cloud)

</div>

---

## 📌 Overview

**FinTrack** is an end-to-end personal finance and expense analytics web application built with **Python, SQL, pandas, NumPy, Matplotlib, Seaborn, Plotly, scikit-learn, and Streamlit**—using only free, open-source tools with zero paid APIs or external AI services.

It helps Indian users manage personal finances privately in **INR (`₹`)**: record or bulk-upload transactions, automatically categorize expenses using **TF-IDF + Naive Bayes**, catch unusual spending spikes with **Isolation Forest**, track budgets with **80% / 100% alerts**, run live analytical **SQL** queries, and forecast upcoming monthly expenses using **chronological walk-forward validation**.

> [!NOTE]
> **Synthetic Dataset Disclosure:** The bundled file [`data/transactions.csv`](data/transactions.csv) contains **7,487 synthetically generated Indian financial transactions** (7,235 expenses, 252 income entries across 8 profiles and 24 months: Jan 2025 – Dec 2026) produced deterministically with [`data/generate_dataset.py`](data/generate_dataset.py) (`SEED = 42`). It does **not** contain real customer or banking data.

---

## 📑 Table of Contents

- [Key Features](#-key-features)
- [Tech Stack](#-tech-stack)
- [Machine Learning & Evaluation](#-machine-learning--evaluation)
- [SQL Analytics Highlights](#-sql-analytics-highlights)
- [Architecture & Database Design](#-architecture--database-design)
- [Project Structure](#-project-structure)
- [Quick Start & Demo Account](#-installation--local-setup)
- [How to Use FinTrack](#-how-to-use-fintrack)
- [Deployment (Streamlit Community Cloud)](#-deployment-streamlit-community-cloud)
- [Testing & Verification](#-testing--verification)
- [What I Learned & Roadmap](#-what-i-learned--future-improvements)
- [Interview Prep & Resume Bullets](#-interview-prep--resume-bullets)
- [Author & License](#-author--license)

---

## ✨ Key Features

| Module | Page | Highlights |
|---|---|---|
| **Authentication** | [`app.py`](app.py) | Registration, login, salted `PBKDF2-HMAC-SHA256` password hashing, session management, one-click demo login |
| **Overview Dashboard** | [`1_Overview_Dashboard.py`](pages/1_Overview_Dashboard.py) | KPI cards (Income, Expenses, Net Savings, Savings Rate), date/type/category/mode filters, monthly bar chart, category donut, spending & savings trends, daily heatmap, budget bars, dynamic insights |
| **Transactions** | [`2_Transactions.py`](pages/2_Transactions.py) | Full CRUD (search, filter, edit, delete), validated CSV bulk import with auto-categorization, Excel-ready CSV export |
| **Add Transaction** | [`3_Add_Transaction.py`](pages/3_Add_Transaction.py) | Manual income/expense entry with live AI category prediction, confidence score & top-3 probabilities |
| **Budget Planner** | [`4_Budget_Planner.py`](pages/4_Budget_Planner.py) | Overall & category-wise monthly limits, copy from previous month, planned vs actual chart, **80% warning** & **>100% exceeded** alerts |
| **AI Categorization** | [`5_AI_Categorization.py`](pages/5_AI_Categorization.py) | Live NLP preprocessing playground, 3-model comparison chart, confusion matrix, bulk audit & manual category overrides |
| **Spending Analytics** | [`6_Spending_Analytics.py`](pages/6_Spending_Analytics.py) | Live SQL analytics (`RANK()`, `LAG()`, `SUM() OVER()`, `HAVING`), recurring expenses, top transactions, Seaborn boxplot & SQL viewer |
| **Unusual Spending** | [`7_Unusual_Spending.py`](pages/7_Unusual_Spending.py) | Isolation Forest behavioral anomaly detection with plain-English explanations (*flagged for review, not confirmed fraud*) |
| **Expense Forecasting** | [`8_Expense_Forecasting.py`](pages/8_Expense_Forecasting.py) | Walk-forward validation comparing 4 models, uncertainty range ribbon, automatic cold-start guard (`≥ 6` months required) |
| **Reports & Settings** | [`9_Reports_and_Settings.py`](pages/9_Reports_and_Settings.py) | Full CSV & printable HTML summary report downloads, profile/password update, sample data loader, privacy notes |

---

## 🧰 Tech Stack

| Layer | Technologies |
|---|---|
| **Programming** | Python 3.10+ (verified on 3.13.1), SQL |
| **Data Analysis & Feature Engineering** | pandas, NumPy, EDA, Excel-compatible CSV import/export |
| **Visualization** | Plotly (interactive dashboards), Matplotlib, Seaborn *(exports open cleanly in Power BI, Tableau & Excel)* |
| **Machine Learning & NLP** | scikit-learn, TF-IDF vectorization, Logistic Regression, Multinomial Naive Bayes, Random Forest, Isolation Forest, Linear & Ridge Regression, Joblib |
| **Database** | SQLite 3 (normalized 3NF schema, foreign keys, `CHECK` constraints, indexes — standard SQL portable to MySQL) |
| **Web Interface** | Streamlit (multi-page app with custom navy & emerald theme) |
| **Testing & Tooling** | pytest, Jupyter Notebook, Git, GitHub, VS Code |

---

## 🤖 Machine Learning & Evaluation

### 1. NLP Expense Categorization ([`ml/train_model.py`](ml/train_model.py))

- **Dataset:** `7,235` synthetic Expense transactions across **12 categories** (`Food and Dining`, `Shopping`, `Transportation`, `Healthcare`, `Education`, `Entertainment`, `Bills and Utilities`, `Rent`, `Groceries`, `Travel`, `Investments`, `Other`) with `321` unique cleaned descriptions.
- **Preprocessing:** Lowercasing, punctuation & receipt-number stripping, domain-safe stopword filtering, and `TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)`.
- **Leak-Free Evaluation:** On a standard stratified 80/20 split, all three models scored `100.00%` because identical synthetic descriptions appeared in both train and test. To measure real generalization on **unseen descriptions**, primary model selection uses **`GroupShuffleSplit` on cleaned descriptions** (`5,393` train / `1,842` test, description-only input).

| Model | Accuracy | Macro Precision | Macro Recall | Macro F1 | Weighted F1 | Status |
|---|---:|---:|---:|---:|---:|:---:|
| **Multinomial Naive Bayes** | **79.26%** | **69.73%** | **59.93%** | **62.22%** | **77.21%** | **Selected** |
| Logistic Regression | 71.77% | 66.37% | 64.17% | 60.73% | 73.04% | Benchmarked |
| Random Forest | 56.24% | 71.20% | 48.65% | 49.28% | 59.56% | Benchmarked |

<table>
  <tr>
    <td align="center" width="50%">
      <img src="assets/model_comparison.png" alt="Model Comparison Chart" width="100%"/>
      <br/><sub><b>Classifier Comparison (Leak-Free Split)</b></sub>
    </td>
    <td align="center" width="50%">
      <img src="assets/confusion_matrix.png" alt="Confusion Matrix" width="100%"/>
      <br/><sub><b>Confusion Matrix — Multinomial Naive Bayes</b></sub>
    </td>
  </tr>
</table>

### 2. Unusual Spending Detection ([`ml/anomaly_detection.py`](ml/anomaly_detection.py))

- **Algorithm:** `IsolationForest(n_estimators=200)` with user-adjustable sensitivity (`1%–15%`, default `5%`).
- **Engineered Features (7):** `log1p(amount)`, 7-day rolling spending frequency, category code, leave-one-out category average ratio, overall historical average spend, day of week, and robust deviation score.
- **Responsible Design:** Flags are explicitly framed as *potentially unusual spending patterns*—never confirmed fraud—with plain-English explanations. Requires at least **15** expense records to build a baseline.
- **Demo Profile Check:** On `951` demo transactions, flags **46** unusual expenses at 5% sensitivity.

### 3. Expense Forecasting ([`ml/forecasting.py`](ml/forecasting.py))

- **Models Compared:** Naive (Last Month), 3-Month Moving Average, Linear Regression, and Ridge Regression with cyclical `sin`/`cos` month seasonality.
- **Validation:** Chronological expanding-window **walk-forward validation** (zero future leakage) scored with **MAE** and **RMSE**, plotted with uncertainty bands. Requires at least **6** months of history.
- **Demo Profile Check:** **Ridge Regression** selected (**RMSE: `₹8,367.60`**, **MAE: `₹7,128.43`**).

---

## 🗄️ SQL Analytics Highlights

All 10 reference queries live in [`database/queries.sql`](database/queries.sql) and execute live via parameterized placeholders (`?`) with strict `user_id` isolation:

| Business Question | SQL Concept Used |
|---|---|
| Total income, expenses, net savings & savings rate | `SUM(CASE WHEN ...)`, `COALESCE` |
| Monthly savings rate trend | CTE (`WITH monthly_totals AS ...`) |
| Category & payment-method expenditure share (%) | Window function `SUM(SUM(amount)) OVER ()` |
| Top 5 spending categories | CTE + `RANK() OVER (ORDER BY total_spent DESC)` |
| Month-over-month expense change (%) | CTE + `LAG() OVER (ORDER BY month)` |
| Budget utilization & alert status | `CROSS JOIN`, `LEFT JOIN`, `CASE` (`On Track` / `Warning` / `Exceeded`) |
| Recurring expense detection | `GROUP BY`, `HAVING COUNT(DISTINCT strftime('%Y-%m', date)) >= 2` |
| Average daily expenditure & highest-value expenses | CTE, `AVG`, `MAX`, `ORDER BY ... DESC LIMIT 10` |

---

## 🏗️ Architecture & Database Design

### System Architecture

```mermaid
flowchart TB
    User["User (Web Browser)"] --> UI["Streamlit Multi-Page App (10 Pages)"]
    UI --> Auth["services/authentication.py"]
    UI --> Analytics["services/analytics.py"]
    UI --> Budget["services/budget.py"]
    UI --> Insights["services/insights.py"]
    UI --> ML["ml/ (NLP, Anomaly Detection, Forecasting)"]

    Auth --> DB["database/db.py (Parameterized SQL)"]
    Analytics --> DB
    Budget --> DB
    Insights --> Analytics
    Insights --> Budget
    DB --> SQLite[("data/fintrack.db")]

    Gen["data/generate_dataset.py"] --> CSV[("data/transactions.csv")]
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

### Data Flow Diagram

```mermaid
flowchart LR
    Input["Manual Entry / CSV Upload"] --> Val["Input & CSV Validation"]
    Val --> NLP["TF-IDF + Naive Bayes"]
    NLP --> Store["SQLite (user_id isolated)"]
    Store --> SQL["SQL Analytics & Budget Alerts"]
    Store --> IF["Isolation Forest"]
    Store --> FC["Walk-Forward Forecasting"]
    SQL --> Dash["Plotly / Seaborn Charts & Reports"]
    IF --> Dash
    FC --> Dash
```

---

## 📁 Project Structure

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
│   ├── generate_dataset.py             # Reproducible synthetic generator (SEED=42)
│   └── transactions.csv                # 7,487 synthetic Indian transactions
├── database/
│   ├── schema.sql                      # Normalized 3NF schema, constraints & indexes
│   ├── queries.sql                     # 10 analytical SQL queries reference
│   └── db.py                           # Parameterized SQLite CRUD layer
├── ml/
│   ├── categorization.py               # Text cleaning & pipeline inference helper
│   ├── train_model.py                  # Leak-free training & evaluation script
│   ├── anomaly_detection.py            # Isolation Forest + plain-English explanations
│   └── forecasting.py                  # Walk-forward forecasting + uncertainty bands
├── models/
│   ├── expense_categorizer.joblib      # Saved TF-IDF + Multinomial Naive Bayes pipeline
│   └── categorization_metrics.json     # Full evaluation metrics & confusion matrices
├── services/
│   ├── authentication.py               # Salted PBKDF2-HMAC-SHA256 & demo seeding
│   ├── analytics.py                    # SQL analytics service
│   ├── budget.py                       # Budget utilization & alert service
│   └── insights.py                     # Dynamic rule-based financial insights
├── notebooks/
│   ├── exploratory_analysis.ipynb      # Executed EDA notebook (Matplotlib & Seaborn)
│   └── model_evaluation.ipynb          # Executed ML training & evaluation notebook
├── utils/                              # Constants, INR formatting, validators & UI theme
├── tests/
│   └── test_fintrack.py                # 10 pytest unit & integration tests
├── assets/
│   ├── model_comparison.png
│   └── confusion_matrix.png
├── .streamlit/config.toml
├── requirements.txt
├── .gitignore
├── LICENSE
└── README.md
```

---

## 🚀 Installation & Local Setup

```powershell
# 1. Clone the repository
git clone https://github.com/harshabad07/ai-personal-finance-expense-manager.git
cd ai-personal-finance-expense-manager

# 2. Create and activate a virtual environment (Windows PowerShell)
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. (Optional) Regenerate dataset & retrain ML models
python data/generate_dataset.py
python -m ml.train_model

# 5. Run automated tests
pytest -v

# 6. Launch the app
streamlit run app.py
```

The app opens at **`http://localhost:8501`**.

### Demo Account

The SQLite database and demo account seed automatically on first launch:

| Field | Value |
|---|---|
| **Email** | `demo@fintrack.in` |
| **Password** | `DemoUser@2026` |
| **One-Click Option** | Click **🚀 Launch Demo Dashboard** on the sign-in screen |

---

## 🧭 How to Use FinTrack

1. **Sign In** with your own account or click **Launch Demo Dashboard** to explore `951` pre-loaded synthetic transactions.
2. **Add or Import Transactions** via **Add Transaction** (live AI category suggestion) or **Transactions → Bulk Import CSV** (leave `category` blank on expenses to auto-categorize).
3. **Plan Budgets** in **Budget Planner** for the current month (`80%` triggers warnings, `>100%` triggers exceeded alerts).
4. **Analyze Trends** on **Overview Dashboard** and **Spending Analytics** using filters for date, type, category, and payment method.
5. **Inspect AI Pages** for NLP classification testing, unusual spending review (`≥ 15` expenses), and expense forecasts (`≥ 6` months).
6. **Export Reports** from **Reports & Settings** as Excel-ready CSV files or printable HTML summary reports.

---

## ☁️ Deployment (Streamlit Community Cloud)

1. Go to [share.streamlit.io](https://share.streamlit.io/) and sign in with GitHub.
2. Click **Create app** → **Deploy a public app from GitHub**.
3. Enter:
   - **Repository:** `harshabad07/ai-personal-finance-expense-manager`
   - **Branch:** `main`
   - **Main file path:** `app.py`
4. Click **Deploy**.

> [!IMPORTANT]
> **SQLite Persistence Limitation:** Streamlit Community Cloud runs in an ephemeral container. New users, transactions, or budgets saved to `data/fintrack.db` may reset when the app sleeps, restarts, or redeploys. Export CSV backups regularly from **Reports & Settings**, or migrate `database/db.py` to a managed MySQL/PostgreSQL database for persistent multi-user hosting.

---

## ✅ Testing & Verification

| Check | Command | Result |
|---|---|---|
| **Unit & Integration Tests** | `python -m pytest -v` | **10 / 10 passed** (auth, hashing, CRUD, user isolation, CSV validation, NLP predictions, budgets, anomaly detection, forecasting, INR formatting) |
| **Jupyter Notebooks** | `python -m nbconvert --execute` | Both notebooks executed end-to-end with **zero errors** |
| **Streamlit Multipage Smoke Test** | `streamlit.testing.v1.AppTest` | **10 / 10 pages** loaded cleanly with **zero exceptions** |

---

## 🔒 Security & Privacy

- Salted **PBKDF2-HMAC-SHA256** password hashing (310,000 iterations) with constant-time verification (`hmac.compare_digest`).
- Parameterized SQL placeholders (`?`) across every database query to prevent SQL injection.
- Strict `user_id` filtering on every transaction, budget, analytics, and ML operation.
- No collection of bank passwords, UPI PINs, OTPs, or card numbers—manual entry and CSV uploads only.
- Local `.db` files and `.streamlit/secrets.toml` are excluded via `.gitignore`.

---

## 💡 What I Learned & Future Improvements

**Key Learnings**
- Preventing **data leakage** matters: naive splitting gave inflated `100%` scores on repeated synthetic descriptions, while `GroupShuffleSplit` revealed honest unseen-text generalization (`79.26%`).
- **Simple probabilistic models** (Multinomial Naive Bayes) outperform deeper trees on small, sparse TF-IDF n-gram vocabularies.
- Analytical **SQL** (`CTE`, `RANK()`, `LAG()`, `SUM() OVER()`, `HAVING`) keeps Python analytics clean, readable, and fast.
- **Leave-one-out** baselines stop large outliers from masking themselves in Isolation Forest.
- **Time-series validation** must be chronological to avoid leaking future spending into training.

**Planned Improvements**
- Add **K-Means clustering** to group months or users into spending personas.
- Support optional **MySQL / PostgreSQL** backend via environment secrets for permanent cloud persistence.
- Add interactive **first-time user onboarding checklist** inside the app.
- Build a companion **Power BI / Tableau** dashboard using exported FinTrack CSV reports.

---

## 🎯 Interview Prep & Resume Bullets

<details>
<summary><b>3 ATS-Friendly Resume Bullet Points (click to expand)</b></summary>
<br/>

- Built **FinTrack**, a personal finance and expense management web app using **Python, SQL (SQLite), pandas, NumPy, Streamlit, Matplotlib, Seaborn, and scikit-learn** with login, Excel-ready CSV import/export, budget alerts, and automated testing (**10/10 pytest passed**).
- Applied **NLP (TF-IDF)** and compared Logistic Regression, **Multinomial Naive Bayes**, and Random Forest on **7,235 synthetic expense transactions (12 categories)** using leak-free `GroupShuffleSplit` (**79.26% accuracy, 62.22% macro F1, 77.21% weighted F1**).
- Performed **EDA and SQL analytics** (CTEs, `JOIN`, `GROUP BY`, `HAVING`, `RANK()`, `LAG()`), implemented **Isolation Forest** unusual spending alerts, and evaluated monthly expense forecasting models with walk-forward validation (**Ridge Regression, RMSE ₹8,367.60**).

</details>

<details>
<summary><b>20 Interview Questions & Short Answers (click to expand)</b></summary>
<br/>

1. **Why SQLite instead of MySQL here?** SQLite needs zero server setup and works smoothly locally and on Streamlit Cloud, while all queries use standard SQL that translates directly to MySQL.
2. **How do you prevent SQL injection?** Every query uses parameterized `?` placeholders—user input is never concatenated into SQL strings.
3. **How are user records kept separate?** Every read, update, delete, budget query, and ML call filters explicitly by the logged-in user's `user_id`.
4. **How are passwords stored?** Salted `PBKDF2-HMAC-SHA256` hashing (`hashlib.pbkdf2_hmac`) and constant-time comparison (`hmac.compare_digest`).
5. **Why TF-IDF instead of deep learning?** Transactions are short text strings; TF-IDF + Naive Bayes is fast, interpretable, runs offline, and avoids paid APIs.
6. **What text cleaning did you apply?** Lowercasing, removing punctuation and receipt numbers, filtering domain-safe stopwords (`via`, `rs`, `inr`, `upi`), and tokenizing.
7. **How did you prevent data leakage?** Grouped identical cleaned descriptions with `GroupShuffleSplit` so no description appeared in both train and test.
8. **Why did Naive Bayes beat Random Forest?** Sparse high-dimensional TF-IDF n-grams with ~240 unique training descriptions suit Naive Bayes well, while trees overfit exact training words.
9. **Why report Macro F1 alongside Accuracy?** Categories are imbalanced (e.g., Food has 1,551 rows vs Travel with 88); Macro F1 weights every category equally.
10. **Why Isolation Forest for unusual spending?** It works without labeled fraud data and isolates unusual combinations of amount, frequency, and category ratio.
11. **Why not label flagged items as "fraud"?** Legitimate big expenses (flights, medical bills) also look unusual—flagging them for review avoids false alarms.
12. **Why leave-one-out category averages?** So a single huge expense does not inflate its own category average and hide itself.
13. **Why walk-forward validation for forecasting?** Time-series data is ordered; random splits leak future months into training.
14. **MAE vs RMSE?** MAE is average rupee error; RMSE penalizes larger errors more heavily.
15. **What SQL concepts did you use?** `JOIN`, `GROUP BY`, `HAVING`, `CASE`, CTEs (`WITH`), `RANK()`, `LAG()`, and `SUM() OVER()`.
16. **How are recurring expenses detected?** Group by merchant/description + category and keep items seen in `≥ 2` distinct months with amount spread `≤ 25%` of average.
17. **What happens if an uploaded CSV omits categories?** Missing Expense categories are flagged and auto-filled by the saved TF-IDF + Naive Bayes pipeline during import.
18. **How are new users with little data handled?** Unusual spending requires `≥ 15` expenses; forecasting requires `≥ 6` months. Otherwise friendly guidance messages are displayed.
19. **What does `joblib` save?** The complete fitted scikit-learn `Pipeline` (`TfidfVectorizer` + trained classifier) in one portable file.
20. **Limitation of SQLite on Streamlit Cloud?** The container filesystem resets on sleep/redeploy, so exporting CSV backups or migrating to MySQL/PostgreSQL is recommended for long-term storage.

</details>

---

## 👤 Author & License

**Harsh Abad**  
Final-Year B.Tech Information Technology Student — Walchand Institute of Technology, Solapur

[![GitHub](https://img.shields.io/badge/GitHub-harshabad07-181717?style=flat-square&logo=github)](https://github.com/harshabad07)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-harshabad07-0A66C2?style=flat-square&logo=linkedin)](https://linkedin.com/in/harshabad07)
[![Email](https://img.shields.io/badge/Email-harshkabad07%40gmail.com-D14836?style=flat-square&logo=gmail&logoColor=white)](mailto:harshkabad07@gmail.com)

This project is licensed under the [MIT License](LICENSE).
