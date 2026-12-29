"""SQLite Star-Schema Warehouse Builder and Query Runner."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from src.customer_analysis import calculate_rfm
from src.data_loader import PROJECT_ROOT, SQLITE_DB_PATH
from src.feature_engineering import engineer_features

SCHEMA_PATH = PROJECT_ROOT / "sql" / "schema.sql"


def _build_dim_dates(df: pd.DataFrame) -> pd.DataFrame:
    """Construct complete date dimension spanning all Order and Ship dates."""
    all_dates = pd.Series(
        pd.concat([df["Order Date"], df["Ship Date"]], ignore_index=True).dropna().unique()
    )
    all_dates = pd.to_datetime(all_dates).sort_values().reset_index(drop=True)
    return pd.DataFrame(
        {
            "date_key": all_dates.dt.strftime("%Y%m%d").astype("int64"),
            "full_date": all_dates.dt.strftime("%Y-%m-%d"),
            "year": all_dates.dt.year.astype("int64"),
            "quarter": all_dates.dt.quarter.astype("int64"),
            "year_quarter": all_dates.dt.year.astype(str) + "-Q" + all_dates.dt.quarter.astype(str),
            "month": all_dates.dt.month.astype("int64"),
            "month_name": all_dates.dt.strftime("%b"),
            "year_month": all_dates.dt.strftime("%Y-%m"),
            "day_of_week": all_dates.dt.day_name(),
        }
    )


def build_sqlite_database(
    df: pd.DataFrame,
    db_path: str | Path | None = None,
    schema_path: str | Path | None = None,
) -> Path:
    """Populate a normalized Star-Schema SQLite database from cleaned data."""
    target_db = Path(db_path) if db_path is not None else SQLITE_DB_PATH
    schema_file = Path(schema_path) if schema_path is not None else SCHEMA_PATH
    target_db.parent.mkdir(parents=True, exist_ok=True)

    featured = engineer_features(df) if "Discount Band" not in df.columns else df.copy()
    featured["Order Date"] = pd.to_datetime(featured["Order Date"])
    featured["Ship Date"] = pd.to_datetime(featured["Ship Date"])

    # Dimension: Customers
    dim_customers = (
        featured[["Customer ID", "Customer Name", "Segment"]]
        .drop_duplicates(subset=["Customer ID"])
        .rename(
            columns={
                "Customer ID": "customer_id",
                "Customer Name": "customer_name",
                "Segment": "segment",
            }
        )
        .sort_values("customer_id")
        .reset_index(drop=True)
    )

    # Dimension: Products (surrogate key resolves minor Product ID name reuse)
    dim_products = (
        featured[["Product ID", "Product Name", "Category", "Sub-Category"]]
        .drop_duplicates(subset=["Product ID", "Product Name"])
        .sort_values(["Product ID", "Product Name"])
        .reset_index(drop=True)
    )
    dim_products.insert(0, "product_key", range(1, len(dim_products) + 1))
    dim_products = dim_products.rename(
        columns={
            "Product ID": "product_id",
            "Product Name": "product_name",
            "Category": "category",
            "Sub-Category": "sub_category",
        }
    )

    # Dimension: Geography
    geo_cols = ["City", "State", "Country", "Postal Code", "Market", "Region", "Market Region"]
    dim_geography = (
        featured[geo_cols]
        .drop_duplicates()
        .sort_values(["Market", "Region", "Country", "State", "City"], na_position="first")
        .reset_index(drop=True)
    )
    dim_geography.insert(0, "geo_key", range(1, len(dim_geography) + 1))
    dim_geography_renamed = dim_geography.rename(
        columns={
            "City": "city",
            "State": "state",
            "Country": "country",
            "Postal Code": "postal_code",
            "Market": "market",
            "Region": "region",
            "Market Region": "market_region",
        }
    )

    # Dimension: Dates
    dim_dates = _build_dim_dates(featured)

    # Merge surrogate keys onto fact rows
    prod_lookup = dim_products[["product_key", "product_id", "product_name"]]
    fact_merged = featured.merge(
        prod_lookup,
        left_on=["Product ID", "Product Name"],
        right_on=["product_id", "product_name"],
        how="left",
    )

    geo_join_work = fact_merged.copy()
    geo_join_work["_postal_join"] = geo_join_work["Postal Code"].fillna("__NULL__")
    geo_lookup = dim_geography.copy()
    geo_lookup["_postal_join"] = geo_lookup["Postal Code"].fillna("__NULL__")
    fact_merged = geo_join_work.merge(
        geo_lookup[["geo_key", "City", "State", "Country", "_postal_join", "Market", "Region"]],
        on=["City", "State", "Country", "_postal_join", "Market", "Region"],
        how="left",
    )

    fact_sales = pd.DataFrame(
        {
            "row_id": fact_merged["Row ID"].astype("int64"),
            "order_id": fact_merged["Order ID"].astype(str),
            "customer_order_key": fact_merged["Customer Order Key"].astype(str),
            "order_date_key": fact_merged["Order Date"].dt.strftime("%Y%m%d").astype("int64"),
            "ship_date_key": fact_merged["Ship Date"].dt.strftime("%Y%m%d").astype("int64"),
            "order_date": fact_merged["Order Date"].dt.strftime("%Y-%m-%d"),
            "ship_date": fact_merged["Ship Date"].dt.strftime("%Y-%m-%d"),
            "shipping_days": fact_merged["Shipping Days"].astype("int64"),
            "ship_mode": fact_merged["Ship Mode"].astype(str),
            "order_priority": fact_merged["Order Priority"].astype(str),
            "customer_id": fact_merged["Customer ID"].astype(str),
            "product_key": fact_merged["product_key"].astype("int64"),
            "geo_key": fact_merged["geo_key"].astype("int64"),
            "sales": fact_merged["Sales"].astype("float64"),
            "quantity": fact_merged["Quantity"].astype("int64"),
            "discount": fact_merged["Discount"].astype("float64"),
            "discount_band": fact_merged["Discount Band"].astype(str),
            "profit": fact_merged["Profit"].astype("float64"),
            "profit_margin_pct": fact_merged["Profit Margin (%)"].astype("float64"),
            "shipping_cost": fact_merged["Shipping Cost"].astype("float64"),
            "is_loss": fact_merged["Is Loss"].astype("int64"),
        }
    )

    # Customer RFM Summary Table
    rfm_df = calculate_rfm(featured)
    customer_rfm = pd.DataFrame(
        {
            "customer_id": rfm_df["Customer ID"].astype(str),
            "customer_name": rfm_df["Customer Name"].astype(str),
            "segment": rfm_df["Segment"].astype(str),
            "primary_market": rfm_df["Primary Market"].astype(str),
            "primary_region": rfm_df["Primary Region"].astype(str),
            "first_order_date": pd.to_datetime(rfm_df["First Order Date"]).dt.strftime("%Y-%m-%d"),
            "last_order_date": pd.to_datetime(rfm_df["Last Order Date"]).dt.strftime("%Y-%m-%d"),
            "recency_days": rfm_df["Recency"].astype("int64"),
            "frequency_orders": rfm_df["Frequency"].astype("int64"),
            "monetary_sales": rfm_df["Monetary"].astype("float64"),
            "total_profit": rfm_df["Total Profit"].astype("float64"),
            "total_quantity": rfm_df["Total Quantity"].astype("int64"),
            "avg_order_value": rfm_df["Avg Order Value"].astype("float64"),
            "profit_margin_pct": rfm_df["Profit Margin (%)"].astype("float64"),
            "r_score": rfm_df["R_Score"].astype("int64"),
            "f_score": rfm_df["F_Score"].astype("int64"),
            "m_score": rfm_df["M_Score"].astype("int64"),
            "rfm_code": rfm_df["RFM_Code"].astype(str),
            "rfm_total_score": rfm_df["RFM_Total_Score"].astype("int64"),
            "rfm_segment": rfm_df["RFM_Segment"].astype(str),
        }
    )

    schema_sql = schema_file.read_text(encoding="utf-8")
    with sqlite3.connect(target_db) as conn:
        conn.executescript(schema_sql)
        dim_customers.to_sql("dim_customers", conn, if_exists="append", index=False)
        dim_products.to_sql("dim_products", conn, if_exists="append", index=False)
        dim_geography_renamed.to_sql("dim_geography", conn, if_exists="append", index=False)
        dim_dates.to_sql("dim_dates", conn, if_exists="append", index=False)
        fact_sales.to_sql("fact_sales", conn, if_exists="append", index=False)
        customer_rfm.to_sql("customer_rfm", conn, if_exists="append", index=False)
        conn.commit()

    return target_db
