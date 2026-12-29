"""Data loading utilities for raw CSV, processed datasets, and SQLite storage."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Iterable

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_CANDIDATES = (
    PROJECT_ROOT / "data" / "raw" / "Global_Superstore2.csv",
    PROJECT_ROOT / "data" / "Global_Superstore2.csv",
)
PROCESSED_DATA_PATH = PROJECT_ROOT / "data" / "processed" / "cleaned_superstore.csv"
SQLITE_DB_PATH = PROJECT_ROOT / "data" / "processed" / "superstore_analytics.db"

REQUIRED_RAW_COLUMNS = (
    "Row ID",
    "Order ID",
    "Order Date",
    "Ship Date",
    "Ship Mode",
    "Customer ID",
    "Customer Name",
    "Segment",
    "City",
    "State",
    "Country",
    "Postal Code",
    "Market",
    "Region",
    "Product ID",
    "Category",
    "Sub-Category",
    "Product Name",
    "Sales",
    "Quantity",
    "Discount",
    "Profit",
    "Shipping Cost",
    "Order Priority",
)


def resolve_raw_data_path(path: str | Path | None = None) -> Path:
    """Resolve the raw Global Superstore CSV path from explicit input or defaults."""
    if path is not None:
        resolved = Path(path)
        if not resolved.exists():
            raise FileNotFoundError(f"Raw dataset not found at: {resolved}")
        return resolved

    for candidate in RAW_DATA_CANDIDATES:
        if candidate.exists():
            return candidate

    searched = ", ".join(str(p) for p in RAW_DATA_CANDIDATES)
    raise FileNotFoundError(f"Raw dataset not found. Searched: {searched}")


def load_raw_data(
    path: str | Path | None = None,
    encodings: Iterable[str] = ("utf-8", "cp1252", "latin1"),
) -> pd.DataFrame:
    """Load the raw Global Superstore CSV with automatic encoding fallback.

    Raises:
        FileNotFoundError: If no raw CSV file exists.
        ValueError: If the file cannot be decoded or lacks required columns.
    """
    csv_path = resolve_raw_data_path(path)
    last_error: Exception | None = None

    df: pd.DataFrame | None = None
    for encoding in encodings:
        try:
            df = pd.read_csv(csv_path, encoding=encoding)
            break
        except UnicodeDecodeError as exc:
            last_error = exc

    if df is None:
        raise ValueError(
            f"Unable to decode '{csv_path}' using encodings {tuple(encodings)}"
        ) from last_error

    missing_cols = [col for col in REQUIRED_RAW_COLUMNS if col not in df.columns]
    if missing_cols:
        raise ValueError(
            f"Raw dataset is missing required columns: {missing_cols}"
        )

    return df


def load_cleaned_data(path: str | Path | None = None) -> pd.DataFrame:
    """Load the cleaned and feature-enriched Superstore CSV dataset."""
    csv_path = Path(path) if path is not None else PROCESSED_DATA_PATH
    if not csv_path.exists():
        raise FileNotFoundError(f"Processed dataset not found at: {csv_path}")

    df = pd.read_csv(csv_path, dtype={"Postal Code": "string"})
    for date_col in ("Order Date", "Ship Date"):
        if date_col in df.columns:
            df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
    return df


def get_sqlite_connection(db_path: str | Path | None = None) -> sqlite3.Connection:
    """Open a SQLite connection to the analytics warehouse."""
    resolved = Path(db_path) if db_path is not None else SQLITE_DB_PATH
    if not resolved.exists():
        raise FileNotFoundError(f"SQLite database not found at: {resolved}")
    return sqlite3.connect(resolved)


def get_data_dictionary(df: pd.DataFrame) -> pd.DataFrame:
    """Build a structured data dictionary for the supplied DataFrame."""
    descriptions = {
        "Row ID": "Unique row identifier in the source transactional extract",
        "Order ID": "Commercial order identifier (shared across line items; minor cross-market ID collisions exist)",
        "Order Date": "Date when the order was placed",
        "Ship Date": "Date when the order was shipped",
        "Ship Mode": "Shipping tier selected (Standard Class, Second Class, First Class, Same Day)",
        "Customer ID": "Regional customer account identifier (each Customer Name holds two regional IDs)",
        "Customer Name": "Full name of the purchasing customer",
        "Segment": "Commercial segment (Consumer, Corporate, Home Office)",
        "City": "Destination city",
        "State": "Destination state or province",
        "Country": "Destination country",
        "Postal Code": "US 5-digit postal code (intentionally null for international orders)",
        "Market": "Global business market (APAC, LATAM, EU, US, EMEA, Africa, Canada)",
        "Region": "Geographic subregion within markets",
        "Product ID": "Catalog product identifier",
        "Category": "Top-level product category (Office Supplies, Technology, Furniture)",
        "Sub-Category": "Product sub-category classification",
        "Product Name": "Product description",
        "Sales": "Transaction line-item revenue in USD",
        "Quantity": "Units sold in the line item",
        "Discount": "Fractional discount applied (0.00 to 0.85)",
        "Profit": "Net transaction profit or loss in USD",
        "Shipping Cost": "Logistics shipping expense in USD",
        "Order Priority": "Fulfillment priority (Critical, High, Medium, Low)",
    }
    rows = []
    for col in df.columns:
        non_null = int(df[col].notna().sum())
        rows.append(
            {
                "Column": col,
                "Dtype": str(df[col].dtype),
                "Non-Null Count": non_null,
                "Missing Count": int(df[col].isna().sum()),
                "Unique Count": int(df[col].nunique(dropna=True)),
                "Sample Value": str(df[col].dropna().iloc[0]) if non_null > 0 else "N/A",
                "Description": descriptions.get(col, "Derived analytical feature"),
            }
        )
    return pd.DataFrame(rows)
