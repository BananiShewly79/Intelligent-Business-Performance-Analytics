"""Chronological sales forecasting and transaction profitability risk modeling."""

from __future__ import annotations

import warnings
from typing import Any

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.statespace.sarimax import SARIMAX


def prepare_monthly_sales_series(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate transaction rows into a continuous monthly sales & profit series."""
    if df.empty:
        return pd.DataFrame(
            columns=["Month", "Sales", "Profit", "Quantity", "Orders", "Profit Margin (%)"]
        )

    work = df.copy()
    work["Order Date"] = pd.to_datetime(work["Order Date"], errors="coerce")
    work = work.dropna(subset=["Order Date"])
    work["Month"] = work["Order Date"].dt.to_period("M").dt.to_timestamp()

    monthly = (
        work.groupby("Month", as_index=False)
        .agg(
            Sales=("Sales", "sum"),
            Profit=("Profit", "sum"),
            Quantity=("Quantity", "sum"),
            Orders=("Order ID", "nunique"),
        )
        .sort_values("Month")
    )

    full_index = pd.date_range(
        start=monthly["Month"].min(),
        end=monthly["Month"].max(),
        freq="MS",
    )
    monthly = (
        monthly.set_index("Month")
        .reindex(full_index, fill_value=0.0)
        .rename_axis("Month")
        .reset_index()
    )
    monthly["Orders"] = monthly["Orders"].astype("int64")
    monthly["Quantity"] = monthly["Quantity"].astype("int64")
    monthly["Profit Margin (%)"] = np.where(
        monthly["Sales"] > 0, (monthly["Profit"] / monthly["Sales"]) * 100.0, 0.0
    )
    return monthly


def evaluate_forecast(actual: np.ndarray | pd.Series, predicted: np.ndarray | pd.Series) -> dict[str, float]:
    """Calculate MAE, RMSE, and safe MAPE for non-zero actual values."""
    y_true = np.asarray(actual, dtype=float)
    y_pred = np.asarray(predicted, dtype=float)
    if len(y_true) == 0:
        return {"MAE": 0.0, "RMSE": 0.0, "MAPE (%)": 0.0}

    mae = float(np.mean(np.abs(y_true - y_pred)))
    rmse = float(np.sqrt(np.mean((y_true - y_pred) ** 2)))
    non_zero = y_true != 0
    if np.any(non_zero):
        mape = float(
            np.mean(np.abs((y_true[non_zero] - y_pred[non_zero]) / y_true[non_zero])) * 100.0
        )
    else:
        mape = 0.0
    return {"MAE": mae, "RMSE": rmse, "MAPE (%)": mape}


def _fit_predict_models(
    train_y: pd.Series,
    steps: int,
) -> dict[str, tuple[np.ndarray, np.ndarray | None, np.ndarray | None]]:
    """Fit baseline and statistical time-series models and forecast `steps` ahead."""
    results: dict[str, tuple[np.ndarray, np.ndarray | None, np.ndarray | None]] = {}
    values = train_y.to_numpy(dtype=float)

    # 1. Seasonal Naive (fallback to last-value naive when < 12 months available)
    if len(values) >= 12:
        seasonal_pattern = values[-12:]
        s_naive = np.resize(seasonal_pattern, steps)
        results["Seasonal Naive"] = (s_naive, None, None)
    else:
        results["Naive (Last Value)"] = (np.full(steps, values[-1]), None, None)

    # 2. Moving Average (6-month trailing window)
    window = min(6, len(values))
    ma_val = float(np.mean(values[-window:]))
    results[f"Moving Average ({window}M)"] = (np.full(steps, ma_val), None, None)

    # 3. Holt-Winters Exponential Smoothing
    if len(values) >= 24:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                hw_fit = ExponentialSmoothing(
                    train_y,
                    trend="add",
                    seasonal="mul" if np.all(values > 0) else "add",
                    seasonal_periods=12,
                    initialization_method="estimated",
                ).fit(optimized=True)
                hw_fc = np.asarray(hw_fit.forecast(steps), dtype=float)
            resid_std = float(np.std(hw_fit.resid, ddof=1)) if len(values) > 2 else 0.0
            ci_half = 1.96 * resid_std * np.sqrt(np.arange(1, steps + 1) * 0.35 + 1.0)
            results["Holt-Winters"] = (hw_fc, hw_fc - ci_half, hw_fc + ci_half)
        except Exception:
            pass

    # 4. SARIMA(1,1,1)(1,1,0,12) with fallback to non-seasonal ARIMA
    if len(values) >= 24:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                sarima_model = SARIMAX(
                    train_y,
                    order=(1, 1, 1),
                    seasonal_order=(1, 1, 0, 12),
                    enforce_stationarity=False,
                    enforce_invertibility=False,
                ).fit(disp=False)
                fc_res = sarima_model.get_forecast(steps=steps)
                mean_fc = np.asarray(fc_res.predicted_mean, dtype=float)
                conf_int = fc_res.conf_int(alpha=0.05)
                lower = np.asarray(conf_int.iloc[:, 0], dtype=float)
                upper = np.asarray(conf_int.iloc[:, 1], dtype=float)
            results["SARIMA(1,1,1)(1,1,0)[12]"] = (mean_fc, lower, upper)
        except Exception:
            pass

    return results


def run_sales_forecasting_pipeline(
    df: pd.DataFrame,
    test_months: int = 12,
    forecast_horizon: int = 12,
) -> dict[str, Any]:
    """Run chronological train/test evaluation and generate future monthly forecasts."""
    monthly = prepare_monthly_sales_series(df)
    if len(monthly) < max(6, test_months + 6):
        raise ValueError(
            f"Insufficient monthly observations ({len(monthly)}) for chronological split "
            f"with test_months={test_months}."
        )

    split_idx = len(monthly) - test_months
    train_df = monthly.iloc[:split_idx].copy()
    test_df = monthly.iloc[split_idx:].copy()

    train_series = train_df.set_index("Month")["Sales"].asfreq("MS")
    test_preds = _fit_predict_models(train_series, steps=len(test_df))

    metrics_rows = []
    backtest_df = test_df[["Month", "Sales"]].rename(columns={"Sales": "Actual"}).copy()

    for model_name, (preds, _, _) in test_preds.items():
        scores = evaluate_forecast(test_df["Sales"].to_numpy(), preds)
        metrics_rows.append({"Model": model_name, **scores})
        backtest_df[model_name] = preds

    metrics_df = pd.DataFrame(metrics_rows).sort_values("RMSE").reset_index(drop=True)
    best_model_name = str(metrics_df.iloc[0]["Model"])

    # Refit on full historical series to produce future forecasts
    full_series = monthly.set_index("Month")["Sales"].asfreq("MS")
    full_preds = _fit_predict_models(full_series, steps=forecast_horizon)
    fc_mean, fc_lower, fc_upper = full_preds.get(
        best_model_name, next(iter(full_preds.values()))
    )
    if fc_lower is None or fc_upper is None:
        best_rmse = float(metrics_df.iloc[0]["RMSE"])
        fc_lower = fc_mean - 1.96 * best_rmse
        fc_upper = fc_mean + 1.96 * best_rmse

    future_dates = pd.date_range(
        start=monthly["Month"].max() + pd.offsets.MonthBegin(1),
        periods=forecast_horizon,
        freq="MS",
    )
    forecast_df = pd.DataFrame(
        {
            "Month": future_dates,
            "Forecast_Sales": np.maximum(0.0, fc_mean),
            "Lower_95": np.maximum(0.0, fc_lower),
            "Upper_95": np.maximum(0.0, fc_upper),
            "Model": best_model_name,
        }
    )

    return {
        "monthly_history": monthly,
        "train_df": train_df,
        "test_df": test_df,
        "metrics": metrics_df,
        "backtest": backtest_df,
        "best_model": best_model_name,
        "forecast": forecast_df,
    }


def train_loss_risk_classifier(df: pd.DataFrame) -> dict[str, Any]:
    """Train a chronological transaction-level loss-risk classifier (train <= 2013, test >= 2014).

    Important:
        Predicts whether an individual transaction line item has negative profit based on
        discount, quantity, shipping cost, category, market, segment, and fulfillment
        attributes. This does not predict future customer purchasing behavior.
    """
    work = df.copy()
    work["Order Date"] = pd.to_datetime(work["Order Date"], errors="coerce")
    work = work.dropna(subset=["Order Date"])
    work["Order Year"] = work["Order Date"].dt.year
    work["Target_Loss"] = (work["Profit"] < 0).astype("int64")

    cat_features = ["Category", "Sub-Category", "Market", "Segment", "Ship Mode", "Order Priority"]
    num_features = ["Discount", "Quantity", "Shipping Cost", "Sales"]
    features = cat_features + num_features

    train_mask = work["Order Year"] < work["Order Year"].max()
    test_mask = work["Order Year"] == work["Order Year"].max()
    if train_mask.sum() < 50 or test_mask.sum() < 20:
        raise ValueError("Insufficient chronological records to train loss-risk classifier.")

    X_train, y_train = work.loc[train_mask, features], work.loc[train_mask, "Target_Loss"]
    X_test, y_test = work.loc[test_mask, features], work.loc[test_mask, "Target_Loss"]

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), num_features),
            ("cat", OneHotEncoder(handle_unknown="ignore"), cat_features),
        ]
    )

    models = {
        "Logistic Regression": Pipeline(
            [
                ("prep", preprocessor),
                ("clf", LogisticRegression(max_iter=1000, random_state=42)),
            ]
        ),
        "Random Forest": Pipeline(
            [
                ("prep", preprocessor),
                ("clf", RandomForestClassifier(n_estimators=120, max_depth=12, random_state=42, n_jobs=-1)),
            ]
        ),
    }

    eval_rows = []
    best_pipe = None
    best_auc = -1.0
    best_name = ""

    for name, pipe in models.items():
        pipe.fit(X_train, y_train)
        preds = pipe.predict(X_test)
        probs = pipe.predict_proba(X_test)[:, 1]
        auc = float(roc_auc_score(y_test, probs))
        eval_rows.append(
            {
                "Model": name,
                "Accuracy": float(accuracy_score(y_test, preds)),
                "Precision": float(precision_score(y_test, preds, zero_division=0)),
                "Recall": float(recall_score(y_test, preds, zero_division=0)),
                "F1": float(f1_score(y_test, preds, zero_division=0)),
                "ROC_AUC": auc,
            }
        )
        if auc > best_auc:
            best_auc = auc
            best_pipe = pipe
            best_name = name

    metrics_df = pd.DataFrame(eval_rows).sort_values("ROC_AUC", ascending=False).reset_index(drop=True)
    return {
        "metrics": metrics_df,
        "best_model_name": best_name,
        "train_rows": int(train_mask.sum()),
        "test_rows": int(test_mask.sum()),
        "test_loss_rate_pct": float(y_test.mean() * 100.0),
        "model": best_pipe,
    }
