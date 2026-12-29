"""Comprehensive test suite for data quality, analytics, SQL, forecasting, and Streamlit app."""

from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.customer_analysis import (
    calculate_rfm,
    compute_customer_concentration,
    summarize_rfm_segments,
)
from src.data_cleaning import clean_superstore_data
from src.data_loader import (
    PROCESSED_DATA_PATH,
    SQLITE_DB_PATH,
    load_cleaned_data,
    load_raw_data,
)
from src.database import build_sqlite_database
from src.feature_engineering import engineer_features
from src.forecasting import (
    evaluate_forecast,
    prepare_monthly_sales_series,
    run_sales_forecasting_pipeline,
    train_loss_risk_classifier,
)
from src.profitability_analysis import (
    analyze_category_profitability,
    analyze_discount_impact,
    compute_executive_kpis,
)
from src.verify_sql import run_sql_validation


@pytest.fixture(scope="module")
def raw_df() -> pd.DataFrame:
    return load_raw_data()


@pytest.fixture(scope="module")
def cleaned_df() -> pd.DataFrame:
    if PROCESSED_DATA_PATH.exists():
        return load_cleaned_data(PROCESSED_DATA_PATH)
    cleaned, _ = clean_superstore_data(load_raw_data())
    return engineer_features(cleaned)


def test_raw_dataset_schema_and_volume(raw_df: pd.DataFrame) -> None:
    assert len(raw_df) == 51290
    assert raw_df.shape[1] == 24
    assert "Order ID" in raw_df.columns
    assert "Profit" in raw_df.columns


def test_missing_and_malformed_input_errors(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        load_raw_data(tmp_path / "does_not_exist.csv")

    bad_csv = tmp_path / "bad.csv"
    bad_csv.write_text("col_a,col_b\n1,2\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing required columns"):
        load_raw_data(bad_csv)

    with pytest.raises(ValueError, match="empty"):
        clean_superstore_data(pd.DataFrame())


def test_cleaning_pipeline_integrity(raw_df: pd.DataFrame) -> None:
    cleaned, report = clean_superstore_data(raw_df)
    assert report["final_rows"] == 51290
    assert report["exact_row_duplicates"] == 0
    assert report["invalid_date_rows_removed"] == 0
    assert report["invalid_ship_before_order_removed"] == 0
    assert report["postal_code_us_missing_count"] == 0
    # Negative profit rows must be preserved (real business losses)
    assert report["loss_making_transactions"] == 12544
    assert (cleaned["Ship Date"] >= cleaned["Order Date"]).all()
    assert (cleaned["Sales"] > 0).all()
    assert (cleaned["Quantity"] >= 1).all()

    # Verify US postal codes are 5-char strings
    us_codes = cleaned.loc[cleaned["Country"] == "United States", "Postal Code"]
    assert us_codes.str.len().eq(5).all()

    # Synthetic exact duplicate row should be deduplicated
    dup_input = pd.concat([raw_df.head(5), raw_df.head(1)], ignore_index=True)
    deduped, dup_report = clean_superstore_data(dup_input)
    assert dup_report["exact_row_duplicates"] == 1
    assert len(deduped) == 5


def test_zero_sales_and_empty_filter_edge_cases(cleaned_df: pd.DataFrame) -> None:
    empty_df = cleaned_df.iloc[0:0].copy()
    empty_kpis = compute_executive_kpis(empty_df)
    assert empty_kpis["total_sales"] == 0.0
    assert empty_kpis["avg_order_value"] == 0.0
    assert empty_kpis["profit_margin_pct"] == 0.0

    # Zero-sales row edge case for feature engineering
    zero_row = cleaned_df.head(2).copy()
    zero_row.loc[zero_row.index[0], "Sales"] = 0.0
    zero_row.loc[zero_row.index[0], "Quantity"] = 0
    featured = engineer_features(zero_row)
    assert np.isfinite(featured["Profit Margin (%)"]).all()
    assert featured["Profit Margin (%)"].iloc[0] == 0.0
    assert featured["Unit Price"].iloc[0] == 0.0


def test_kpi_and_profitability_calculations(cleaned_df: pd.DataFrame) -> None:
    kpis = compute_executive_kpis(cleaned_df)
    expected_aov = kpis["total_sales"] / kpis["total_orders"]
    assert kpis["total_orders"] == cleaned_df["Order ID"].nunique()
    assert abs(kpis["avg_order_value"] - expected_aov) < 1e-6
    assert abs(kpis["total_sales"] - float(cleaned_df["Sales"].sum())) < 1e-4
    assert abs(kpis["total_profit"] - float(cleaned_df["Profit"].sum())) < 1e-4

    cat_df, subcat_df = analyze_category_profitability(cleaned_df)
    assert abs(cat_df["Total_Sales"].sum() - kpis["total_sales"]) < 1e-4
    assert abs(subcat_df["Total_Profit"].sum() - kpis["total_profit"]) < 1e-4

    disc_df, corr = analyze_discount_impact(cleaned_df)
    assert len(disc_df) == 5
    assert corr["pearson_r_discount_margin"] < -0.5


def test_rfm_scoring_and_edge_cases(cleaned_df: pd.DataFrame) -> None:
    rfm = calculate_rfm(cleaned_df)
    assert len(rfm) == cleaned_df["Customer ID"].nunique()
    for col in ("R_Score", "F_Score", "M_Score"):
        assert rfm[col].between(1, 5).all()

    summary = summarize_rfm_segments(rfm)
    assert abs(summary["Revenue_Share (%)"].sum() - 100.0) < 1e-6
    assert abs(summary["Customer_Share (%)"].sum() - 100.0) < 1e-6

    conc = compute_customer_concentration(rfm)
    assert 0.0 < conc["top_10_pct_revenue_share"] <= conc["top_20_pct_revenue_share"] <= 100.0

    # Small / tied subset should not crash quantile scoring
    tiny = cleaned_df.head(3).copy()
    tiny_rfm = calculate_rfm(tiny)
    assert not tiny_rfm.empty
    assert calculate_rfm(cleaned_df.iloc[0:0]).empty


def test_sqlite_warehouse_and_sql_reconciliation(
    cleaned_df: pd.DataFrame, tmp_path: Path
) -> None:
    db_file = SQLITE_DB_PATH if SQLITE_DB_PATH.exists() else build_sqlite_database(
        cleaned_df, db_path=tmp_path / "test_analytics.db"
    )
    sql_results = run_sql_validation(db_file)
    assert len(sql_results["data_quality.sql"]) == 5
    assert len(sql_results["sales_analysis.sql"]) == 10
    assert len(sql_results["customer_analysis.sql"]) == 5

    # Verify zero orphan keys from data_quality query #3
    with sqlite3.connect(db_file) as conn:
        orphans = conn.execute(
            """
            SELECT COUNT(*) FROM fact_sales f
            LEFT JOIN dim_customers c ON f.customer_id = c.customer_id
            LEFT JOIN dim_products p ON f.product_key = p.product_key
            LEFT JOIN dim_geography g ON f.geo_key = g.geo_key
            LEFT JOIN dim_dates d ON f.order_date_key = d.date_key
            WHERE c.customer_id IS NULL OR p.product_key IS NULL
               OR g.geo_key IS NULL OR d.date_key IS NULL
            """
        ).fetchone()[0]
    assert orphans == 0


def test_chronological_forecasting_and_classifier(cleaned_df: pd.DataFrame) -> None:
    monthly = prepare_monthly_sales_series(cleaned_df)
    assert len(monthly) == 48

    zero_eval = evaluate_forecast([0.0, 0.0], [1.0, 2.0])
    assert zero_eval["MAPE (%)"] == 0.0

    fc = run_sales_forecasting_pipeline(cleaned_df, test_months=12, forecast_horizon=6)
    assert fc["train_df"]["Month"].max() < fc["test_df"]["Month"].min()
    assert len(fc["forecast"]) == 6
    assert (fc["forecast"]["Lower_95"] <= fc["forecast"]["Forecast_Sales"]).all()
    assert (fc["forecast"]["Forecast_Sales"] <= fc["forecast"]["Upper_95"]).all()
    assert fc["metrics"].iloc[0]["MAPE (%)"] < 15.0

    clf = train_loss_risk_classifier(cleaned_df)
    assert clf["metrics"].iloc[0]["ROC_AUC"] > 0.90


def test_streamlit_app_smoke_and_empty_filter() -> None:
    from streamlit.testing.v1 import AppTest

    at = AppTest.from_file(str(PROJECT_ROOT / "app" / "streamlit_app.py"), default_timeout=30)
    at.run()
    assert not at.exception

    # Switch through every page to verify zero runtime exceptions
    for page_name in [
        "Sales Analysis",
        "Customer Analysis",
        "Product Analysis",
        "Forecasting",
        "Data Explorer",
        "Home",
    ]:
        at.sidebar.radio[0].set_value(page_name).run()
        assert not at.exception

    # Simulate empty filter result (deselect all markets)
    at.sidebar.multiselect[0].set_value([]).run()
    assert not at.exception
    assert len(at.warning) >= 1
