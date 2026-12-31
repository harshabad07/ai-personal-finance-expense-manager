"""Monthly expense forecasting module with time-based validation.

Compares baseline methods (Naive Last Month, 3-Month Moving Average) against
Linear Regression and Ridge Regression with cyclical seasonality features.
Uses strictly chronological (time-based) evaluation with MAE and RMSE.
"""

from typing import Any, Dict, List

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression, Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error

MIN_MONTHS_REQUIRED = 6


def _build_monthly_series(transactions_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate expense transactions to a continuous monthly series."""
    exp_df = transactions_df[transactions_df["transaction_type"] == "Expense"].copy()
    if exp_df.empty:
        return pd.DataFrame(columns=["month_dt", "month", "expenses", "t", "sin_m", "cos_m"])

    exp_df["date_dt"] = pd.to_datetime(exp_df["date"], errors="coerce")
    exp_df = exp_df.dropna(subset=["date_dt"])
    exp_df["month_period"] = exp_df["date_dt"].dt.to_period("M")

    monthly = (
        exp_df.groupby("month_period", as_index=False)["amount"]
        .sum()
        .rename(columns={"amount": "expenses"})
    )
    # Fill missing months with 0 or keep continuous calendar grid
    full_range = pd.period_range(monthly["month_period"].min(), monthly["month_period"].max(), freq="M")
    monthly = (
        monthly.set_index("month_period")
        .reindex(full_range, fill_value=0.0)
        .rename_axis("month_period")
        .reset_index()
    )

    monthly["month_dt"] = monthly["month_period"].dt.to_timestamp()
    monthly["month"] = monthly["month_period"].astype(str)
    monthly["t"] = np.arange(len(monthly), dtype=float)
    m_num = monthly["month_dt"].dt.month.astype(float)
    monthly["sin_m"] = np.sin(2 * np.pi * m_num / 12.0)
    monthly["cos_m"] = np.cos(2 * np.pi * m_num / 12.0)
    return monthly[["month_dt", "month", "expenses", "t", "sin_m", "cos_m"]]


def _forecast_model_step(model_name: str, train_df: pd.DataFrame, future_df: pd.DataFrame) -> np.ndarray:
    """Fit a named forecasting model on train_df and predict for future_df."""
    y_train = train_df["expenses"].values.astype(float)
    if model_name == "Naive (Last Month)":
        return np.repeat(y_train[-1], len(future_df))
    if model_name == "3-Month Moving Avg":
        window = min(3, len(y_train))
        return np.repeat(float(np.mean(y_train[-window:])), len(future_df))

    X_train = train_df[["t", "sin_m", "cos_m"]].values
    X_future = future_df[["t", "sin_m", "cos_m"]].values

    if model_name == "Linear Regression":
        model = LinearRegression()
    elif model_name == "Ridge Regression":
        model = Ridge(alpha=2.0)
    else:
        raise ValueError(f"Unknown model: {model_name}")

    model.fit(X_train, y_train)
    preds = model.predict(X_future)
    return np.maximum(0.0, preds)


def _rmse(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(np.sqrt(mean_squared_error(y_true, y_pred)))


def forecast_monthly_expenses(
    transactions_df: pd.DataFrame,
    horizon: int = 3,
    exclude_incomplete_current: bool = True,
) -> Dict[str, Any]:
    """Evaluate baseline & regression models chronologically and forecast future expenses."""
    if transactions_df is None or transactions_df.empty:
        return {
            "status": "insufficient_data",
            "message": f"No expense history available. At least {MIN_MONTHS_REQUIRED} months of expense data are required for forecasting.",
        }

    monthly = _build_monthly_series(transactions_df)

    # Optionally drop the very latest month if it has fewer than half-month coverage compared to prior dates
    exp_dates = pd.to_datetime(
        transactions_df[transactions_df["transaction_type"] == "Expense"]["date"],
        errors="coerce",
    ).dropna()
    if exclude_incomplete_current and not exp_dates.empty and len(monthly) > MIN_MONTHS_REQUIRED:
        latest_date = exp_dates.max()
        if latest_date.day < 22 and str(latest_date.to_period("M")) == monthly["month"].iloc[-1]:
            monthly = monthly.iloc[:-1].reset_index(drop=True)
            monthly["t"] = np.arange(len(monthly), dtype=float)

    if len(monthly) < MIN_MONTHS_REQUIRED:
        return {
            "status": "insufficient_data",
            "message": (
                f"Insufficient historical data ({len(monthly)} month(s) found). "
                f"At least {MIN_MONTHS_REQUIRED} months of expense history are required for reliable time-based validation and forecasting."
            ),
            "months_available": len(monthly),
        }

    horizon = int(min(max(horizon, 1), 6))
    # Expanding-window walk-forward validation (strictly chronological, zero leakage)
    val_size = min(3, max(2, len(monthly) // 4))
    start_train_len = len(monthly) - val_size

    model_names = [
        "Naive (Last Month)",
        "3-Month Moving Avg",
        "Linear Regression",
        "Ridge Regression",
    ]
    comparison_rows: List[Dict[str, Any]] = []
    val_predictions: Dict[str, List[float]] = {}
    y_val_true = monthly["expenses"].iloc[start_train_len:].values

    for name in model_names:
        preds: List[float] = []
        for split_idx in range(start_train_len, len(monthly)):
            train_slice = monthly.iloc[:split_idx]
            test_slice = monthly.iloc[split_idx : split_idx + 1]
            pred = float(_forecast_model_step(name, train_slice, test_slice)[0])
            preds.append(pred)
        val_predictions[name] = preds
        mae = float(mean_absolute_error(y_val_true, preds))
        rmse = _rmse(y_val_true, np.array(preds))
        comparison_rows.append({
            "Model": name,
            "MAE (₹)": round(mae, 2),
            "RMSE (₹)": round(rmse, 2),
            "Validation Months": val_size,
        })

    comparison_df = pd.DataFrame(comparison_rows).sort_values("RMSE (₹)").reset_index(drop=True)
    best_model = str(comparison_df.iloc[0]["Model"])
    best_rmse = float(comparison_df.iloc[0]["RMSE (₹)"])
    best_mae = float(comparison_df.iloc[0]["MAE (₹)"])

    # Build future calendar months
    last_dt = monthly["month_dt"].iloc[-1]
    future_rows = []
    for step in range(1, horizon + 1):
        fut_dt = last_dt + pd.DateOffset(months=step)
        m_num = float(fut_dt.month)
        future_rows.append({
            "month_dt": fut_dt,
            "month": fut_dt.strftime("%Y-%m"),
            "t": float(len(monthly) - 1 + step),
            "sin_m": np.sin(2 * np.pi * m_num / 12.0),
            "cos_m": np.cos(2 * np.pi * m_num / 12.0),
        })
    future_df = pd.DataFrame(future_rows)
    point_forecasts = _forecast_model_step(best_model, monthly, future_df)

    # Uncertainty band scales with horizon step
    band_factors = np.array([1.0 + 0.15 * i for i in range(horizon)])
    margin = np.maximum(best_rmse, np.std(monthly["expenses"].values) * 0.5) * band_factors
    future_df["forecast"] = np.round(point_forecasts, 2)
    future_df["lower_bound"] = np.round(np.maximum(0.0, point_forecasts - margin), 2)
    future_df["upper_bound"] = np.round(point_forecasts + margin, 2)

    val_df = monthly.iloc[start_train_len:][["month", "expenses"]].copy()
    val_df["predicted"] = np.round(val_predictions[best_model], 2)

    return {
        "status": "ok",
        "message": (
            f"Evaluated 4 models using chronological walk-forward validation ({val_size} held-out month(s)). "
            f"Best model: {best_model} (RMSE: ₹{best_rmse:,.0f})."
        ),
        "best_model": best_model,
        "best_mae": best_mae,
        "best_rmse": best_rmse,
        "months_available": len(monthly),
        "validation_months": val_size,
        "historical_df": monthly[["month_dt", "month", "expenses"]].copy(),
        "validation_df": val_df.reset_index(drop=True),
        "forecast_df": future_df[["month_dt", "month", "forecast", "lower_bound", "upper_bound"]].copy(),
        "comparison_df": comparison_df,
    }
