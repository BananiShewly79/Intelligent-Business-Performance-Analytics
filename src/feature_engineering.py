"""Feature engineering transformations for retail transaction analytics."""

from __future__ import annotations

import numpy as np
import pandas as pd


DISCOUNT_BAND_ORDER = (
    "No Discount (0%)",
    "Low (1%-10%)",
    "Moderate (11%-20%)",
    "High (21%-40%)",
    "Deep (>40%)",
)


def classify_discount_band(discount_series: pd.Series) -> pd.Series:
    """Assign each transaction's fractional discount to a readable band."""
    bins = [-0.001, 0.0, 0.10, 0.20, 0.40, 1.001]
    labels = list(DISCOUNT_BAND_ORDER)
    return pd.cut(discount_series, bins=bins, labels=labels, include_lowest=True).astype(
        "string"
    )


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add calendar, shipping, profitability, and pricing features to cleaned data."""
    if df.empty:
        return df.copy()

    out = df.copy()
    out["Order Date"] = pd.to_datetime(out["Order Date"], errors="coerce")
    out["Ship Date"] = pd.to_datetime(out["Ship Date"], errors="coerce")

    # Calendar dimensions
    out["Order Year"] = out["Order Date"].dt.year.astype("int64")
    out["Order Quarter"] = out["Order Date"].dt.quarter.astype("int64")
    out["Order YearQuarter"] = (
        out["Order Year"].astype(str) + "-Q" + out["Order Quarter"].astype(str)
    )
    out["Order Month"] = out["Order Date"].dt.month.astype("int64")
    out["Order Month Name"] = out["Order Date"].dt.strftime("%b")
    out["Order YearMonth"] = out["Order Date"].dt.strftime("%Y-%m")
    out["Order Day of Week"] = out["Order Date"].dt.day_name()

    # Fulfillment / shipping lead time
    out["Shipping Days"] = (out["Ship Date"] - out["Order Date"]).dt.days.astype("int64")

    # Unit economics and margins (guarded against zero/non-positive denominators)
    out["Unit Price"] = np.where(
        out["Quantity"] > 0, out["Sales"] / out["Quantity"], 0.0
    )
    out["Profit Margin (%)"] = np.where(
        out["Sales"] > 0, (out["Profit"] / out["Sales"]) * 100.0, 0.0
    )
    out["Shipping Cost Ratio (%)"] = np.where(
        out["Sales"] > 0, (out["Shipping Cost"] / out["Sales"]) * 100.0, 0.0
    )
    out["Discount Band"] = classify_discount_band(out["Discount"])

    out["Profitability Status"] = np.select(
        [out["Profit"] > 0, out["Profit"] < 0],
        ["Profitable", "Loss-making"],
        default="Break-even",
    )
    out["Is Loss"] = (out["Profit"] < 0).astype("int64")

    # Composite customer-order identifier (distinguishes minor cross-market Order ID collisions)
    out["Customer Order Key"] = (
        out["Order ID"].astype(str) + "__" + out["Customer ID"].astype(str)
    )
    out["Market Region"] = out["Market"].astype(str) + " - " + out["Region"].astype(str)

    return out
