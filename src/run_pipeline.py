"""End-to-end batch pipeline generating processed datasets and SQLite warehouse."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd

from src.customer_analysis import calculate_rfm, compute_customer_concentration, summarize_rfm_segments
from src.data_cleaning import clean_superstore_data, save_cleaned_data
from src.data_loader import PROJECT_ROOT, SQLITE_DB_PATH, load_raw_data
from src.database import build_sqlite_database
from src.feature_engineering import engineer_features
from src.forecasting import run_sales_forecasting_pipeline
from src.profitability_analysis import (
    analyze_category_profitability,
    analyze_discount_impact,
    analyze_geographic_performance,
    analyze_product_profitability,
    compute_executive_kpis,
)


def run_all(output_dir: Path | None = None) -> dict[str, object]:
    """Run cleaning, feature engineering, analytics, forecasting, and SQLite load."""
    processed_dir = output_dir or (PROJECT_ROOT / "data" / "processed")
    processed_dir.mkdir(parents=True, exist_ok=True)

    raw_df = load_raw_data()
    cleaned_df, quality_report = clean_superstore_data(raw_df)
    featured_df = engineer_features(cleaned_df)

    cleaned_path = save_cleaned_data(featured_df, processed_dir / "cleaned_superstore.csv")

    rfm_df = calculate_rfm(featured_df)
    rfm_path = processed_dir / "superstore_rfm.csv"
    rfm_df.to_csv(rfm_path, index=False, encoding="utf-8")

    fc_res = run_sales_forecasting_pipeline(featured_df, test_months=12, forecast_horizon=12)
    forecast_path = processed_dir / "sales_forecast_2015.csv"
    fc_res["forecast"].to_csv(forecast_path, index=False, encoding="utf-8")

    metrics_path = processed_dir / "forecast_model_metrics.csv"
    fc_res["metrics"].to_csv(metrics_path, index=False, encoding="utf-8")

    db_path = build_sqlite_database(
        featured_df,
        db_path=processed_dir / "superstore_analytics.db",
    )

    kpis = compute_executive_kpis(featured_df)
    cat_df, subcat_df = analyze_category_profitability(featured_df)
    prod_df = analyze_product_profitability(featured_df)
    disc_df, disc_corr = analyze_discount_impact(featured_df)
    mkt_df, reg_df, ctry_df = analyze_geographic_performance(featured_df)
    rfm_summary = summarize_rfm_segments(rfm_df)
    concentration = compute_customer_concentration(rfm_df)

    summary = {
        "quality_report": quality_report,
        "kpis": kpis,
        "rfm_concentration": concentration,
        "discount_correlation": disc_corr,
        "best_forecast_model": fc_res["best_model"],
        "forecast_metrics": fc_res["metrics"].to_dict(orient="records"),
        "artifacts": {
            "cleaned_csv": str(cleaned_path),
            "rfm_csv": str(rfm_path),
            "forecast_csv": str(forecast_path),
            "forecast_metrics_csv": str(metrics_path),
            "sqlite_db": str(db_path),
        },
        "top_category": cat_df.iloc[0]["Category"],
        "loss_making_subcategory": subcat_df.sort_values("Total_Profit").iloc[0]["Sub-Category"],
        "top_market": mkt_df.iloc[0]["Market"],
        "top_product_profit": prod_df.iloc[0]["Product Name"],
        "top_rfm_segment": rfm_summary.iloc[0]["RFM_Segment"],
    }

    summary_path = processed_dir / "pipeline_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    # Quick SQLite reconciliation check
    with sqlite3.connect(db_path) as conn:
        sql_sales, sql_profit, sql_orders, sql_qty = conn.execute(
            "SELECT SUM(sales), SUM(profit), COUNT(DISTINCT order_id), SUM(quantity) FROM fact_sales"
        ).fetchone()
    assert abs(sql_sales - kpis["total_sales"]) < 1e-4
    assert abs(sql_profit - kpis["total_profit"]) < 1e-4
    assert sql_orders == kpis["total_orders"]
    assert sql_qty == kpis["total_quantity"]

    return summary


if __name__ == "__main__":
    result = run_all()
    print(json.dumps(result, indent=2))
