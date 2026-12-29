"""Data cleaning and quality validation pipeline for Global Superstore."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.data_loader import PROCESSED_DATA_PATH, REQUIRED_RAW_COLUMNS


def _parse_dates(series: pd.Series) -> pd.Series:
    """Parse DD-MM-YYYY strings first, falling back to flexible day-first parsing."""
    parsed = pd.to_datetime(series, format="%d-%m-%Y", errors="coerce")
    missing_mask = parsed.isna() & series.notna()
    if missing_mask.any():
        parsed.loc[missing_mask] = pd.to_datetime(
            series.loc[missing_mask], dayfirst=True, errors="coerce"
        )
    return parsed


def _format_postal_code(series: pd.Series) -> pd.Series:
    """Normalize US numeric postal codes into zero-padded 5-character strings."""
    numeric = pd.to_numeric(series, errors="coerce")
    formatted = pd.Series(pd.NA, index=series.index, dtype="string")
    valid = numeric.notna()
    formatted.loc[valid] = numeric.loc[valid].astype("int64").astype(str).str.zfill(5)
    return formatted


def clean_superstore_data(
    raw_df: pd.DataFrame,
    drop_exact_duplicates: bool = True,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Clean raw Global Superstore data and return `(cleaned_df, quality_report)`.

    Cleaning decisions:
    1. Validate required schema columns and non-empty input.
    2. Trim leading/trailing whitespace in string fields (`Product Name`, etc.).
    3. Parse `Order Date` and `Ship Date` explicitly; drop rows only if dates
       cannot be parsed or `Ship Date < Order Date` (none in source dataset).
    4. Coerce numeric columns (`Sales`, `Quantity`, `Discount`, `Profit`, `Shipping Cost`).
    5. Preserve negative `Profit` rows because they represent real commercial losses.
    6. Normalize `Postal Code` as zero-padded 5-digit strings for US rows while
       preserving missing values (`<NA>`) for non-US orders instead of imputing fake codes.
    7. Remove exact full-row duplicates if present; retain split-shipment rows sharing
       `(Order ID, Product ID)` that differ by `Row ID` or `Shipping Cost`.
    """
    if raw_df.empty:
        raise ValueError("Input raw DataFrame is empty.")

    missing_cols = [col for col in REQUIRED_RAW_COLUMNS if col not in raw_df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")

    df = raw_df.copy()
    initial_rows = len(df)

    # Trim whitespace from all string/object columns.
    whitespace_fixed = 0
    for col in df.select_dtypes(include=["object", "string"]).columns:
        non_null = df[col].notna()
        original = df.loc[non_null, col].astype(str)
        stripped = original.str.strip()
        whitespace_fixed += int((original != stripped).sum())
        df.loc[non_null, col] = stripped

    # Exact duplicate diagnostics before deduplication.
    exact_row_duplicates = int(df.duplicated().sum())
    business_cols = [col for col in df.columns if col != "Row ID"]
    duplicates_excl_row_id = int(df.duplicated(subset=business_cols).sum())
    split_line_order_product = int(df.duplicated(subset=["Order ID", "Product ID"]).sum())

    if drop_exact_duplicates and exact_row_duplicates > 0:
        df = df.drop_duplicates().reset_index(drop=True)

    # Parse Order Date and Ship Date safely.
    df["Order Date"] = _parse_dates(df["Order Date"])
    df["Ship Date"] = _parse_dates(df["Ship Date"])
    invalid_dates = int((df["Order Date"].isna() | df["Ship Date"].isna()).sum())
    if invalid_dates > 0:
        df = df.dropna(subset=["Order Date", "Ship Date"]).reset_index(drop=True)

    invalid_ship_sequence = int((df["Ship Date"] < df["Order Date"]).sum())
    if invalid_ship_sequence > 0:
        df = df[df["Ship Date"] >= df["Order Date"]].reset_index(drop=True)

    # Coerce numerical metrics and validate business ranges.
    numeric_cols = ("Sales", "Quantity", "Discount", "Profit", "Shipping Cost")
    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    invalid_numeric_rows = int(df[list(numeric_cols)].isna().any(axis=1).sum())
    if invalid_numeric_rows > 0:
        df = df.dropna(subset=list(numeric_cols)).reset_index(drop=True)

    non_positive_sales = int((df["Sales"] <= 0).sum())
    non_positive_qty = int((df["Quantity"] <= 0).sum())
    out_of_range_discount = int(((df["Discount"] < 0) | (df["Discount"] > 1)).sum())
    negative_shipping = int((df["Shipping Cost"] < 0).sum())

    valid_mask = (
        (df["Sales"] > 0)
        & (df["Quantity"] > 0)
        & (df["Discount"] >= 0)
        & (df["Discount"] <= 1)
        & (df["Shipping Cost"] >= 0)
    )
    dropped_invalid_values = int((~valid_mask).sum())
    if dropped_invalid_values > 0:
        df = df.loc[valid_mask].reset_index(drop=True)

    df["Quantity"] = df["Quantity"].astype("int64")
    df["Row ID"] = pd.to_numeric(df["Row ID"], errors="coerce").astype("int64")
    df["Postal Code"] = _format_postal_code(df["Postal Code"])

    # Standardize text casing for categorical columns while preserving proper names.
    for cat_col in ("Ship Mode", "Segment", "Market", "Region", "Category", "Sub-Category", "Order Priority"):
        df[cat_col] = df[cat_col].astype(str).str.strip()

    # Sort chronologically for clean downstream time-series and warehouse loading.
    df = df.sort_values(["Order Date", "Row ID"]).reset_index(drop=True)

    quality_report: dict[str, Any] = {
        "initial_rows": initial_rows,
        "final_rows": len(df),
        "rows_removed": initial_rows - len(df),
        "whitespace_values_trimmed": whitespace_fixed,
        "exact_row_duplicates": exact_row_duplicates,
        "duplicates_excluding_row_id": duplicates_excl_row_id,
        "split_order_product_lines": split_line_order_product,
        "invalid_date_rows_removed": invalid_dates,
        "invalid_ship_before_order_removed": invalid_ship_sequence,
        "invalid_numeric_rows_removed": invalid_numeric_rows,
        "non_positive_sales_rows": non_positive_sales,
        "non_positive_quantity_rows": non_positive_qty,
        "out_of_range_discount_rows": out_of_range_discount,
        "negative_shipping_rows": negative_shipping,
        "loss_making_transactions": int((df["Profit"] < 0).sum()),
        "zero_profit_transactions": int((df["Profit"] == 0).sum()),
        "postal_code_missing_count": int(df["Postal Code"].isna().sum()),
        "postal_code_us_missing_count": int(
            df.loc[df["Country"] == "United States", "Postal Code"].isna().sum()
        ),
        "order_date_min": df["Order Date"].min().strftime("%Y-%m-%d"),
        "order_date_max": df["Order Date"].max().strftime("%Y-%m-%d"),
        "ship_date_min": df["Ship Date"].min().strftime("%Y-%m-%d"),
        "ship_date_max": df["Ship Date"].max().strftime("%Y-%m-%d"),
        "unique_order_ids": int(df["Order ID"].nunique()),
        "unique_customer_ids": int(df["Customer ID"].nunique()),
        "unique_customer_names": int(df["Customer Name"].nunique()),
        "unique_product_ids": int(df["Product ID"].nunique()),
        "unique_product_names": int(df["Product Name"].nunique()),
    }

    return df, quality_report


def save_cleaned_data(df: pd.DataFrame, output_path: str | Path | None = None) -> Path:
    """Save the cleaned DataFrame to UTF-8 CSV and return the saved path."""
    target = Path(output_path) if output_path is not None else PROCESSED_DATA_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(target, index=False, encoding="utf-8")
    return target
