"""Product, category, regional, and discount profitability analytics."""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from src.feature_engineering import DISCOUNT_BAND_ORDER, classify_discount_band


def compute_executive_kpis(df: pd.DataFrame) -> dict[str, Any]:
    """Compute core commercial KPIs reconciling across Python, SQL, and Power BI."""
    if df.empty:
        return {
            "total_sales": 0.0,
            "total_profit": 0.0,
            "total_orders": 0,
            "total_customer_orders": 0,
            "total_quantity": 0,
            "total_shipping_cost": 0.0,
            "avg_order_value": 0.0,
            "profit_margin_pct": 0.0,
            "unique_customers": 0,
            "unique_customer_names": 0,
            "unique_products": 0,
            "avg_discount_pct": 0.0,
            "loss_making_rows": 0,
            "loss_making_pct": 0.0,
        }

    total_sales = float(df["Sales"].sum())
    total_profit = float(df["Profit"].sum())
    total_orders = int(df["Order ID"].nunique())
    customer_order_count = int(df[["Order ID", "Customer ID"]].drop_duplicates().shape[0])
    total_quantity = int(df["Quantity"].sum())
    loss_rows = int((df["Profit"] < 0).sum())

    return {
        "total_sales": total_sales,
        "total_profit": total_profit,
        "total_orders": total_orders,
        "total_customer_orders": customer_order_count,
        "total_quantity": total_quantity,
        "total_shipping_cost": float(df["Shipping Cost"].sum()),
        "avg_order_value": total_sales / total_orders if total_orders > 0 else 0.0,
        "profit_margin_pct": (total_profit / total_sales * 100.0) if total_sales > 0 else 0.0,
        "unique_customers": int(df["Customer ID"].nunique()),
        "unique_customer_names": int(df["Customer Name"].nunique()),
        "unique_products": int(df["Product Name"].nunique()),
        "avg_discount_pct": float(df["Discount"].mean() * 100.0),
        "loss_making_rows": loss_rows,
        "loss_making_pct": (loss_rows / len(df) * 100.0) if len(df) > 0 else 0.0,
    }


def _aggregate_profitability(df: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    """Shared rollup helper computing sales, profit, margin, discount, and loss metrics."""
    if df.empty:
        return pd.DataFrame(columns=group_cols)

    work = df.copy()
    work["_is_loss"] = (work["Profit"] < 0).astype("int64")
    grouped = (
        work.groupby(group_cols, as_index=False, observed=True)
        .agg(
            Total_Sales=("Sales", "sum"),
            Total_Profit=("Profit", "sum"),
            Total_Quantity=("Quantity", "sum"),
            Order_Count=("Order ID", "nunique"),
            Line_Items=("Row ID", "count"),
            Avg_Discount=("Discount", "mean"),
            Total_Shipping=("Shipping Cost", "sum"),
            Loss_Line_Items=("_is_loss", "sum"),
        )
    )
    grouped["Profit_Margin (%)"] = np.where(
        grouped["Total_Sales"] > 0,
        (grouped["Total_Profit"] / grouped["Total_Sales"]) * 100.0,
        0.0,
    )
    grouped["Avg_Discount (%)"] = grouped["Avg_Discount"] * 100.0
    grouped["Loss_Rate (%)"] = np.where(
        grouped["Line_Items"] > 0,
        (grouped["Loss_Line_Items"] / grouped["Line_Items"]) * 100.0,
        0.0,
    )
    return grouped.drop(columns=["Avg_Discount"])


def analyze_category_profitability(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Return Category-level and Sub-Category-level profitability tables."""
    cat_df = _aggregate_profitability(df, ["Category"]).sort_values(
        "Total_Sales", ascending=False
    )
    subcat_df = _aggregate_profitability(df, ["Category", "Sub-Category"]).sort_values(
        "Total_Profit", ascending=False
    )
    return cat_df.reset_index(drop=True), subcat_df.reset_index(drop=True)


def analyze_product_profitability(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize product-level revenue, profit, margin, and discount exposure."""
    prod_df = _aggregate_profitability(df, ["Product Name", "Category", "Sub-Category"])
    return prod_df.sort_values("Total_Profit", ascending=False).reset_index(drop=True)


def analyze_discount_impact(df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, float]]:
    """Analyze profitability across discount bands plus observational correlation stats.

    Note:
        Correlations indicate statistical association, not causal proof that discounts
        alone cause lower profit.
    """
    if df.empty:
        return pd.DataFrame(), {
            "pearson_r_discount_profit": 0.0,
            "pearson_p_value": 1.0,
            "spearman_rho_discount_profit": 0.0,
            "pearson_r_discount_margin": 0.0,
        }

    work = df.copy()
    if "Discount Band" not in work.columns:
        work["Discount Band"] = classify_discount_band(work["Discount"])
    if "Profit Margin (%)" not in work.columns:
        work["Profit Margin (%)"] = np.where(
            work["Sales"] > 0, (work["Profit"] / work["Sales"]) * 100.0, 0.0
        )

    band_summary = _aggregate_profitability(work, ["Discount Band"])
    order_map = {band: idx for idx, band in enumerate(DISCOUNT_BAND_ORDER)}
    band_summary["_order"] = band_summary["Discount Band"].map(order_map).fillna(99)
    band_summary = band_summary.sort_values("_order").drop(columns=["_order"]).reset_index(drop=True)

    if len(work) >= 3 and work["Discount"].nunique() > 1:
        r_prof, p_prof = stats.pearsonr(work["Discount"], work["Profit"])
        rho_prof, _ = stats.spearmanr(work["Discount"], work["Profit"])
        r_margin, _ = stats.pearsonr(work["Discount"], work["Profit Margin (%)"])
    else:
        r_prof, p_prof, rho_prof, r_margin = 0.0, 1.0, 0.0, 0.0

    corr_stats = {
        "pearson_r_discount_profit": float(r_prof),
        "pearson_p_value": float(p_prof),
        "spearman_rho_discount_profit": float(rho_prof),
        "pearson_r_discount_margin": float(r_margin),
    }
    return band_summary, corr_stats


def analyze_geographic_performance(
    df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Return Market, Market-Region, and Country profitability summaries."""
    market_df = _aggregate_profitability(df, ["Market"]).sort_values(
        "Total_Sales", ascending=False
    )
    region_df = _aggregate_profitability(df, ["Market", "Region"]).sort_values(
        "Total_Profit", ascending=False
    )
    country_df = _aggregate_profitability(df, ["Country", "Market"]).sort_values(
        "Total_Sales", ascending=False
    )
    return (
        market_df.reset_index(drop=True),
        region_df.reset_index(drop=True),
        country_df.reset_index(drop=True),
    )
