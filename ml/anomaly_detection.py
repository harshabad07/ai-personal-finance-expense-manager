"""Isolation Forest unusual spending detection module for FinTrack.

IMPORTANT: This module identifies *potentially unusual* spending patterns relative
to a user's own historical behavior. It does NOT classify transactions as
confirmed fraud.
"""

from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from utils.formatting import format_inr

MIN_EXPENSES_REQUIRED = 15
DAY_NAMES = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


def _build_features(exp_df: pd.DataFrame) -> pd.DataFrame:
    """Engineer behavioral spending features for Isolation Forest."""
    df = exp_df.copy()
    df["date_dt"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date_dt"]).sort_values("date_dt").reset_index(drop=True)

    df["amount"] = df["amount"].astype(float)
    df["log_amount"] = np.log1p(df["amount"])
    df["day_of_week"] = df["date_dt"].dt.dayofweek
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)

    # Category code (ordinal encoding for numeric input)
    cats = sorted(df["category"].astype(str).unique().tolist())
    cat_map = {c: i for i, c in enumerate(cats)}
    df["category_code"] = df["category"].map(cat_map).astype(float)

    # Leave-one-out category historical average so outliers don't inflate their own baseline
    cat_sum = df.groupby("category")["amount"].transform("sum")
    cat_cnt = df.groupby("category")["amount"].transform("count")
    overall_mean = float(df["amount"].mean()) if len(df) > 0 else 1.0
    loo_cat_mean = np.where(cat_cnt > 1, (cat_sum - df["amount"]) / (cat_cnt - 1), overall_mean)
    df["cat_hist_avg"] = np.maximum(loo_cat_mean, 1.0)
    df["cat_amount_ratio"] = df["amount"] / df["cat_hist_avg"]

    # Overall leave-one-out historical mean & std
    total_sum = float(df["amount"].sum())
    total_cnt = len(df)
    loo_overall_mean = (total_sum - df["amount"]) / max(total_cnt - 1, 1)
    df["hist_avg_spend"] = np.maximum(loo_overall_mean, 1.0)

    overall_std = float(df["amount"].std(ddof=0))
    if overall_std < 1e-6:
        overall_std = 1.0
    df["overall_zscore"] = (df["amount"] - loo_overall_mean) / overall_std

    # Category robust z-score using leave-one-out median & IQR where available
    cat_stds = df.groupby("category")["amount"].transform(lambda s: s.std(ddof=0) if len(s) > 2 else overall_std)
    cat_stds = cat_stds.replace(0, overall_std).fillna(overall_std)
    df["deviation_from_pattern"] = (df["amount"] - df["cat_hist_avg"]) / np.maximum(cat_stds, 1.0)

    # Spending frequency: number of expense transactions within 7-day rolling window
    date_vals = df["date_dt"].values.astype("datetime64[D]").astype(np.int64)
    freqs = []
    for d in date_vals:
        freqs.append(int(np.sum((date_vals >= d - 6) & (date_vals <= d))))
    df["spending_frequency_7d"] = freqs

    return df


def _generate_explanation(row: pd.Series) -> str:
    """Create a plain-English explanation for why a transaction was flagged."""
    reasons: List[str] = []
    amt = float(row["amount"])
    cat = str(row["category"])
    cat_avg = float(row["cat_hist_avg"])
    ratio = float(row["cat_amount_ratio"])
    z_dev = float(row["deviation_from_pattern"])
    overall_z = float(row["overall_zscore"])
    freq = int(row["spending_frequency_7d"])
    dow = int(row["day_of_week"])

    if ratio >= 2.2:
        reasons.append(
            f"Amount ({format_inr(amt)}) is {ratio:.1f}× higher than your typical {cat} average ({format_inr(cat_avg)})."
        )
    elif overall_z >= 2.0:
        reasons.append(
            f"Amount ({format_inr(amt)}) is notably above your overall average expense ({format_inr(row['hist_avg_spend'])})."
        )

    if z_dev >= 2.0:
        reasons.append(f"High deviation (+{z_dev:.1f}σ) from your usual {cat} spending pattern.")
    elif ratio <= 0.15 and cat_avg >= 1000:
        reasons.append(
            f"Unusually small amount for {cat} compared with your typical average ({format_inr(cat_avg)})."
        )

    if freq >= 10:
        reasons.append(f"Occurred during a high-activity week ({freq} expenses in 7 days).")

    if dow >= 5 and ratio >= 1.5:
        reasons.append(f"Elevated weekend ({DAY_NAMES[dow]}) spending in {cat}.")

    if not reasons:
        reasons.append(
            f"Combination of amount ({format_inr(amt)}), timing ({DAY_NAMES[dow]}), "
            f"and category ({cat}) stands out from your usual pattern."
        )

    return " ".join(reasons)


def detect_unusual_spending(
    transactions_df: pd.DataFrame,
    contamination: float = 0.05,
    random_state: int = 42,
) -> Dict[str, Any]:
    """Run Isolation Forest on a user's Expense transactions.

    Returns a dictionary containing status, user-friendly message, summary metrics,
    full scored DataFrame, and flagged transactions with explanations.
    """
    if transactions_df is None or transactions_df.empty:
        return {
            "status": "insufficient_data",
            "message": "No transactions found yet. Add at least 15 expense records to enable unusual spending detection.",
            "total_checked": 0,
            "flagged_count": 0,
            "flagged_df": pd.DataFrame(),
            "scored_df": pd.DataFrame(),
        }

    exp_df = transactions_df[transactions_df["transaction_type"] == "Expense"].copy()
    if len(exp_df) < MIN_EXPENSES_REQUIRED:
        return {
            "status": "insufficient_data",
            "message": (
                f"Insufficient transaction history ({len(exp_df)} expense record(s)). "
                f"At least {MIN_EXPENSES_REQUIRED} expense transactions are required to establish a reliable spending baseline."
            ),
            "total_checked": len(exp_df),
            "flagged_count": 0,
            "flagged_df": pd.DataFrame(),
            "scored_df": pd.DataFrame(),
        }

    contamination = float(min(max(contamination, 0.01), 0.20))
    feat_df = _build_features(exp_df)

    feature_cols = [
        "log_amount",
        "spending_frequency_7d",
        "category_code",
        "cat_amount_ratio",
        "hist_avg_spend",
        "day_of_week",
        "deviation_from_pattern",
    ]
    X = feat_df[feature_cols].replace([np.inf, -np.inf], np.nan).fillna(0.0).values
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    model = IsolationForest(
        n_estimators=200,
        contamination=contamination,
        random_state=random_state,
    )
    preds = model.fit_predict(X_scaled)
    raw_scores = model.decision_function(X_scaled)

    # Convert decision function so higher anomaly_score = more unusual (0 to 100 scale)
    s_min, s_max = float(raw_scores.min()), float(raw_scores.max())
    if abs(s_max - s_min) > 1e-9:
        norm_risk = (s_max - raw_scores) / (s_max - s_min) * 100.0
    else:
        norm_risk = np.zeros_like(raw_scores)

    feat_df["is_unusual"] = preds == -1
    feat_df["anomaly_score"] = np.round(norm_risk, 1)
    feat_df["decision_score"] = np.round(raw_scores, 4)

    flagged = feat_df[feat_df["is_unusual"]].copy()
    if not flagged.empty:
        flagged["explanation"] = flagged.apply(_generate_explanation, axis=1)
        flagged = flagged.sort_values("anomaly_score", ascending=False).reset_index(drop=True)
        # Severity label (never calls anything "confirmed fraud")
        flagged["review_level"] = np.where(
            flagged["anomaly_score"] >= 80,
            "High Deviation",
            np.where(flagged["anomaly_score"] >= 55, "Moderate Deviation", "Mild Deviation"),
        )

    feat_df = feat_df.sort_values("date_dt", ascending=False).reset_index(drop=True)
    return {
        "status": "ok",
        "message": (
            f"Analyzed {len(feat_df)} expense transactions using Isolation Forest "
            f"({len(flagged)} flagged as potentially unusual — review recommended, not confirmed fraud)."
        ),
        "total_checked": len(feat_df),
        "flagged_count": len(flagged),
        "flagged_df": flagged,
        "scored_df": feat_df,
    }
