"""Customer value and RFM segmentation analytics."""

from __future__ import annotations

import numpy as np
import pandas as pd


RFM_SEGMENT_ORDER = (
    "Champions",
    "Loyal Customers",
    "Potential Loyalists",
    "New Customers",
    "Promising",
    "Need Attention",
    "At Risk",
    "Hibernating / Reactivate",
)


def _assign_quantile_score(
    series: pd.Series,
    bins: int = 5,
    reverse: bool = False,
) -> pd.Series:
    """Assign integer scores 1..bins robustly even with heavy ties or tiny inputs."""
    n = len(series)
    if n == 0:
        return pd.Series(dtype="int64")
    if series.nunique() == 1:
        return pd.Series(np.full(n, (bins + 1) // 2, dtype="int64"), index=series.index)

    effective_bins = min(bins, n)
    ranked = series.rank(method="first", ascending=True)
    raw_labels = list(range(effective_bins, 0, -1)) if reverse else list(range(1, effective_bins + 1))
    scored = pd.qcut(ranked, q=effective_bins, labels=raw_labels)
    if effective_bins < bins:
        # Scale small sample scores cleanly into 1..bins range
        vals = scored.astype("float64")
        scaled = np.round(1 + (vals - 1) * (bins - 1) / max(1, effective_bins - 1))
        return pd.Series(scaled.astype("int64"), index=series.index)
    return scored.astype("int64")


def _classify_rfm_segment(row: pd.Series) -> str:
    """Map R, F, M scores (1-5) into actionable behavioral customer segments."""
    r, f, m = int(row["R_Score"]), int(row["F_Score"]), int(row["M_Score"])
    if r >= 4 and f >= 4 and m >= 4:
        return "Champions"
    if r >= 3 and f >= 4:
        return "Loyal Customers"
    if r >= 4 and f in (2, 3):
        return "Potential Loyalists"
    if r >= 4 and f == 1:
        return "New Customers"
    if r == 3 and f <= 3 and m >= 3:
        return "Promising"
    if r == 3 and f <= 3:
        return "Need Attention"
    if r <= 2 and (f >= 3 or m >= 3):
        return "At Risk"
    return "Hibernating / Reactivate"


def calculate_rfm(
    df: pd.DataFrame,
    customer_col: str = "Customer ID",
    snapshot_date: pd.Timestamp | None = None,
) -> pd.DataFrame:
    """Compute Recency, Frequency, Monetary metrics, scores, and segments.

    Notes:
        - `Frequency` counts distinct `Order ID` per customer entity.
        - By default uses `Customer ID` (1,590 regional customer accounts); passing
          `customer_col="Customer Name"` rolls up across dual regional accounts.
        - RFM segmentation is descriptive behavioral grouping, not a purchase forecast.
    """
    if df.empty:
        return pd.DataFrame(
            columns=[
                customer_col,
                "Customer Name",
                "Segment",
                "Primary Market",
                "Primary Region",
                "Last Order Date",
                "First Order Date",
                "Recency",
                "Frequency",
                "Monetary",
                "Total Profit",
                "Total Quantity",
                "Avg Order Value",
                "Profit Margin (%)",
                "R_Score",
                "F_Score",
                "M_Score",
                "RFM_Code",
                "RFM_Total_Score",
                "RFM_Segment",
            ]
        )

    work = df.copy()
    work["Order Date"] = pd.to_datetime(work["Order Date"], errors="coerce")
    ref_date = (
        pd.Timestamp(snapshot_date)
        if snapshot_date is not None
        else work["Order Date"].max() + pd.Timedelta(days=1)
    )

    def _mode_value(series: pd.Series) -> str:
        modes = series.mode()
        return str(modes.iloc[0]) if not modes.empty else str(series.iloc[0])

    agg_spec: dict[str, tuple[str, object]] = {
        "Last Order Date": ("Order Date", "max"),
        "First Order Date": ("Order Date", "min"),
        "Frequency": ("Order ID", "nunique"),
        "Monetary": ("Sales", "sum"),
        "Total Profit": ("Profit", "sum"),
        "Total Quantity": ("Quantity", "sum"),
        "Segment": ("Segment", _mode_value),
        "Primary Market": ("Market", _mode_value),
        "Primary Region": ("Region", _mode_value),
    }
    if customer_col != "Customer Name":
        agg_spec["Customer Name"] = ("Customer Name", "first")

    rfm = work.groupby(customer_col, as_index=False).agg(**agg_spec)
    rfm["Recency"] = (ref_date - rfm["Last Order Date"]).dt.days.astype("int64")
    rfm["Avg Order Value"] = np.where(
        rfm["Frequency"] > 0, rfm["Monetary"] / rfm["Frequency"], 0.0
    )
    rfm["Profit Margin (%)"] = np.where(
        rfm["Monetary"] > 0, (rfm["Total Profit"] / rfm["Monetary"]) * 100.0, 0.0
    )

    rfm["R_Score"] = _assign_quantile_score(rfm["Recency"], bins=5, reverse=True)
    rfm["F_Score"] = _assign_quantile_score(rfm["Frequency"], bins=5, reverse=False)
    rfm["M_Score"] = _assign_quantile_score(rfm["Monetary"], bins=5, reverse=False)
    rfm["RFM_Code"] = (
        rfm["R_Score"].astype(str)
        + rfm["F_Score"].astype(str)
        + rfm["M_Score"].astype(str)
    )
    rfm["RFM_Total_Score"] = rfm["R_Score"] + rfm["F_Score"] + rfm["M_Score"]
    rfm["RFM_Segment"] = rfm.apply(_classify_rfm_segment, axis=1)

    ordered_cols = [
        customer_col,
        *([] if customer_col == "Customer Name" else ["Customer Name"]),
        "Segment",
        "Primary Market",
        "Primary Region",
        "First Order Date",
        "Last Order Date",
        "Recency",
        "Frequency",
        "Monetary",
        "Total Profit",
        "Total Quantity",
        "Avg Order Value",
        "Profit Margin (%)",
        "R_Score",
        "F_Score",
        "M_Score",
        "RFM_Code",
        "RFM_Total_Score",
        "RFM_Segment",
    ]
    return rfm[ordered_cols].sort_values("Monetary", ascending=False).reset_index(drop=True)


def summarize_rfm_segments(rfm_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate customer counts, revenue share, and averages per RFM segment."""
    if rfm_df.empty:
        return pd.DataFrame()

    total_rev = float(rfm_df["Monetary"].sum())
    total_cust = len(rfm_df)
    summary = (
        rfm_df.groupby("RFM_Segment", as_index=False)
        .agg(
            Customers=("Recency", "count"),
            Total_Sales=("Monetary", "sum"),
            Total_Profit=("Total Profit", "sum"),
            Avg_Recency=("Recency", "mean"),
            Avg_Frequency=("Frequency", "mean"),
            Avg_Monetary=("Monetary", "mean"),
            Avg_Order_Value=("Avg Order Value", "mean"),
        )
    )
    summary["Customer_Share (%)"] = np.where(
        total_cust > 0, (summary["Customers"] / total_cust) * 100.0, 0.0
    )
    summary["Revenue_Share (%)"] = np.where(
        total_rev > 0, (summary["Total_Sales"] / total_rev) * 100.0, 0.0
    )
    summary["Profit_Margin (%)"] = np.where(
        summary["Total_Sales"] > 0,
        (summary["Total_Profit"] / summary["Total_Sales"]) * 100.0,
        0.0,
    )
    return summary.sort_values("Total_Sales", ascending=False).reset_index(drop=True)


def compute_customer_concentration(rfm_df: pd.DataFrame) -> dict[str, float]:
    """Measure Pareto concentration (top 10% and top 20% customer revenue shares)."""
    if rfm_df.empty or float(rfm_df["Monetary"].sum()) <= 0:
        return {
            "total_customers": 0,
            "top_10_pct_customers": 0,
            "top_10_pct_revenue_share": 0.0,
            "top_20_pct_customers": 0,
            "top_20_pct_revenue_share": 0.0,
        }

    ranked = rfm_df.sort_values("Monetary", ascending=False).reset_index(drop=True)
    total_sales = float(ranked["Monetary"].sum())
    n = len(ranked)
    n10 = max(1, int(np.ceil(n * 0.10)))
    n20 = max(1, int(np.ceil(n * 0.20)))
    return {
        "total_customers": n,
        "top_10_pct_customers": n10,
        "top_10_pct_revenue_share": float(ranked.iloc[:n10]["Monetary"].sum() / total_sales * 100.0),
        "top_20_pct_customers": n20,
        "top_20_pct_revenue_share": float(ranked.iloc[:n20]["Monetary"].sum() / total_sales * 100.0),
    }
