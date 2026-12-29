# Data Quality & Validation Report

**Dataset:** `Global_Superstore2.csv` (`data/raw/Global_Superstore2.csv`)  
**Cleaned Output:** `data/processed/cleaned_superstore.csv`  
**Warehouse:** `data/processed/superstore_analytics.db` (SQLite Star Schema)

---

## 1. Ingestion & Encoding Audit

| Attribute | Observed Value | Resolution |
|---|---|---|
| Source Encoding | `cp1252` (Windows-1252) | Decoded cleanly via `cp1252` fallback (`utf-8` failed on byte `0xf6` / Latin accents such as `São Paulo`); normalized output exported as UTF-8. |
| Raw Shape | `51,290` rows x `24` columns | All 24 expected schema fields verified present. |
| Date Span (Order Date) | `2011-01-01` to `2014-12-31` | Parsed deterministically via `%d-%m-%Y`; `0` invalid or unparseable dates. |
| Date Span (Ship Date) | `2011-01-03` to `2015-01-07` | `0` rows violated chronological sequence (`Ship Date < Order Date`). |

---

## 2. Completeness & Missingness Audit

- **23 of 24 columns** contain `0` missing values across all `51,290` rows.
- **`Postal Code`** contains `41,296` missing entries (`80.51%`):
  - **United States (`9,994` rows):** `0` missing postal codes (`100%` populated, normalized to zero-padded 5-digit strings).
  - **International (`41,296` rows):** `100%` missing by design in the source extract.
  - **Decision:** Missing international postal codes are preserved as `<NA>` / SQL `NULL` rather than imputed with synthetic placeholders.

---

## 3. Duplication & Entity Granularity Audit

| Check | Count | Decision & Rationale |
|---|---|---|
| Exact Full-Row Duplicates | `0` | Verified across all 24 columns. |
| Exact Business Duplicates (excluding `Row ID`) | `0` | Verified across all 23 non-key columns. |
| Shared `(Order ID, Product ID)` Pairs | `38` | Investigated: rows differ by `Row ID`, `Quantity`/`Sales`, or `Shipping Cost` (split shipments/line entries); retained intact. |
| Whitespace Anomalies | `16` values | Leading/trailing whitespace trimmed across string columns (`Product Name`). |

### Important Structural Findings
1. **Dual Customer Account IDs (`1,590` IDs vs `795` Names):** Every `Customer Name` holds exactly `2` regional `Customer ID`s (one 5-digit account suffix across US/EU/APAC/LATAM and one 4-digit account suffix across Africa/EMEA/Canada). `Customer ID` maps 1-to-1 to `(Customer Name, Segment)`.
2. **Product ID Reuse (`10,292` Product IDs vs `10,768` `(Product ID, Product Name)` pairs):** A small subset of catalog `Product ID` strings map to multiple `Product Name` strings. Consequently, `dim_products` uses a surrogate primary key `product_key` keyed on `(Product ID, Product Name)`.
3. **Cross-Customer `Order ID` Collisions (`25,035` unique `Order ID`s vs `25,753` unique `(Order ID, Customer ID)` pairs):** Minor order ID prefix collisions occur across different customers/markets. Both `COUNT(DISTINCT order_id)` (`25,035` — standard BI convention) and `COUNT(DISTINCT customer_order_key)` (`25,753`) are tracked so Python, SQL, Power BI, and Streamlit reconcile identically.

---

## 4. Numerical Range & Loss-Record Retention

| Field | Min | Max | Invalid Rows | Policy |
|---|---:|---:|---:|---|
| `Sales` | `$0.44` | `$22,638.48` | `0` (`<= 0`) | Retained all rows |
| `Quantity` | `1` | `14` | `0` (`<= 0`) | Retained all rows |
| `Discount` | `0.00` | `0.85` | `0` (`<0` or `>1`) | Retained all rows |
| `Profit` | `-$6,599.98` | `$8,399.98` | N/A | **`12,544` negative-profit (`24.46%`) & `668` zero-profit rows retained** as valid commercial outcomes |
| `Shipping Cost` | `$0.00` | `$933.57` | `0` (`< 0`) | Retained all rows |

---

## 5. Cross-Layer Validation Summary

- **Python vs SQLite Star Schema Reconciliation:** `SUM(sales)` (`$12,642,501.91`), `SUM(profit)` (`$1,467,457.29`), `COUNT(DISTINCT order_id)` (`25,035`), and `SUM(quantity)` (`178,312`) match to `< 1e-4` precision.
- **Referential Integrity:** `0` orphan foreign keys across `fact_sales` -> `dim_customers`, `dim_products`, `dim_geography`, and `dim_dates`.
