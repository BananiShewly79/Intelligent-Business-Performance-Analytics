"""Execute and validate all SQL analytics scripts against the SQLite warehouse."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

from src.data_loader import PROJECT_ROOT, SQLITE_DB_PATH, load_cleaned_data
from src.profitability_analysis import compute_executive_kpis


def _split_sql_statements(sql_text: str) -> list[str]:
    """Split SQL file contents into executable statements, ignoring empty comments."""
    statements: list[str] = []
    buffer: list[str] = []
    for line in sql_text.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        buffer.append(line)
        if stripped.endswith(";"):
            stmt = "\n".join(buffer).strip()
            if stmt:
                statements.append(stmt)
            buffer = []
    tail = "\n".join(buffer).strip()
    if tail:
        statements.append(tail)
    return statements


def run_sql_validation(db_path: Path | None = None) -> dict[str, list[dict[str, object]]]:
    """Run every query in sql/*.sql and reconcile headline KPIs with Python."""
    resolved_db = db_path or SQLITE_DB_PATH
    sql_dir = PROJECT_ROOT / "sql"
    sql_files = [
        sql_dir / "data_quality.sql",
        sql_dir / "sales_analysis.sql",
        sql_dir / "customer_analysis.sql",
    ]

    outputs: dict[str, list[dict[str, object]]] = {}
    with sqlite3.connect(resolved_db) as conn:
        for sql_file in sql_files:
            stmts = _split_sql_statements(sql_file.read_text(encoding="utf-8"))
            file_results: list[dict[str, object]] = []
            for idx, stmt in enumerate(stmts, start=1):
                df_res = pd.read_sql_query(stmt, conn)
                file_results.append(
                    {
                        "query_index": idx,
                        "rows": len(df_res),
                        "columns": list(df_res.columns),
                        "preview": df_res.head(5).to_dict(orient="records"),
                    }
                )
            outputs[sql_file.name] = file_results

        # Reconcile SQL headline KPIs with Python compute_executive_kpis
        py_kpis = compute_executive_kpis(load_cleaned_data())
        sql_kpi = pd.read_sql_query(
            """
            SELECT
                SUM(sales) AS total_sales,
                SUM(profit) AS total_profit,
                COUNT(DISTINCT order_id) AS total_orders,
                COUNT(DISTINCT customer_order_key) AS total_customer_orders,
                SUM(quantity) AS total_quantity
            FROM fact_sales
            """,
            conn,
        ).iloc[0]

        assert abs(float(sql_kpi["total_sales"]) - py_kpis["total_sales"]) < 1e-4
        assert abs(float(sql_kpi["total_profit"]) - py_kpis["total_profit"]) < 1e-4
        assert int(sql_kpi["total_orders"]) == py_kpis["total_orders"]
        assert int(sql_kpi["total_customer_orders"]) == py_kpis["total_customer_orders"]
        assert int(sql_kpi["total_quantity"]) == py_kpis["total_quantity"]

    return outputs


if __name__ == "__main__":
    res = run_sql_validation()
    for fname, queries in res.items():
        print(f"=== {fname}: {len(queries)} queries passed ===")
        for q in queries:
            print(f"  Q{q['query_index']}: {q['rows']} rows -> {q['columns']}")
