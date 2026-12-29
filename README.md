# Intelligent Business Performance & Profitability Analytics Platform

**End-to-End Business Intelligence, Customer RFM Segmentation, Profitability Diagnostics, Predictive Analytics, Power BI Dashboards, and Interactive Streamlit Web Application**

---

## 1. Project Overview & Business Problem

Retail and e-commerce organizations accumulate large transaction logs across orders, products, discounts, regions, and fulfillment channels, yet raw records alone rarely clarify why profitability erodes or where commercial growth concentrates.

This end-to-end analytics platform transforms **51,290 historical retail transactions** (`2011–2014`) from the **Global Superstore** dataset into decision-ready intelligence across Python, SQLite SQL, Power BI Desktop, and Streamlit to answer core commercial questions:

- **Revenue & Profit Drivers:** Which categories, subcategories, products, and markets generate revenue vs. net profit?
- **Margin Erosion:** How do discount tiers relate to negative-profit transactions (`24.46%` loss rate)?
- **Customer Value & Retention:** Who are the highest-value customers (`RFM Champions`) and which high-spend accounts are slipping (`At Risk`)?
- **Forward Demand Planning:** What does seasonal time-series forecasting (`SARIMA`) project for monthly sales, and how accurately can we flag high-risk loss configurations before quote approval?

---

## 2. Project Objectives Achieved

1. **Dataset Acquisition & Structural Profiling:** Audited raw `cp1252` CSV (`51,290` rows, `24` columns), entity cardinalities, and encoding/date nuances.
2. **Data Cleaning & Feature Engineering:** Built a deterministic Python cleaning pipeline (`src/data_cleaning.py`) and derived margin, shipping lead time, and discount-band features (`src/feature_engineering.py`).
3. **Exploratory Data Analysis (EDA):** Generated 12+ statistical charts across time trends, categories, products, markets, distributions, and correlations.
4. **Customer Intelligence (RFM Segmentation):** Segmented `1,590` customer accounts (`795` unique customer names) into 8 RFM tiers and measured Pareto revenue concentration.
5. **Product, Discount & Geographic Profitability:** Quantified sub-category losses (`Tables`), discount margin erosion (`r = -0.847`), and country-level loss clusters.
6. **Forecasting & Predictive Modeling:** Benchmarked 4 chronological forecasting models on unseen 2014 data (`SARIMA` achieved `9.51%` MAPE) plus a chronological transaction loss-risk classifier (`Random Forest` `0.979` ROC-AUC).
7. **SQL Star-Schema Data Warehouse:** Modeled normalized `fact_sales` and 4 dimension tables + `customer_rfm` in SQLite (`sql/schema.sql`) with 20 validated analytical queries.
8. **Power BI & Streamlit Deliverables:** Delivered a 3-page interactive `.pbix` + `.pbip` Power BI solution and a 6-page Streamlit web application with automated `pytest` validation.

---

## 3. Technology Stack

- **Data Engineering & Analytics:** Python 3.12, Pandas, NumPy, SciPy
- **Visualization:** Matplotlib, Seaborn, Plotly
- **Statistical Forecasting & ML:** Statsmodels (`SARIMAX`, Holt-Winters, Seasonal Decomposition), Scikit-Learn (`RandomForestClassifier`, `LogisticRegression`)
- **Database & Query Layer:** SQLite 3 (Star Schema DDL + Analytical SQL)
- **Business Intelligence:** Microsoft Power BI Desktop (`.pbix`, `.pbip`, TMSL `model.bim`, DAX)
- **Interactive Web App:** Streamlit
- **Testing & Notebooks:** Pytest, Streamlit `AppTest`, Jupyter / `nbformat` / `nbclient`

---

## 4. Project Architecture & Folder Structure

```text
Intelligent-Business-Performance-Analytics/
├── .streamlit/
│   └── config.toml                 # Streamlit serif theme & executive color tokens
├── app/
│   └── streamlit_app.py              # 6-page interactive Streamlit web application
├── dashboard/
│   ├── business_performance.pbix     # Compiled Power BI Desktop dashboard (3 pages, imported data)
│   ├── business_performance.pbip     # Power BI Project entry point
│   ├── business_performance.SemanticModel/  # TMSL model.bim, M queries, relationships & DAX measures
│   └── business_performance.Report/         # 3-page report layout definition
├── data/
│   ├── Global_Superstore2.csv        # Original dataset file
│   ├── raw/Global_Superstore2.csv    # Raw dataset staging copy
│   └── processed/
│       ├── cleaned_superstore.csv    # UTF-8 cleaned & feature-enriched transactions
│       ├── superstore_rfm.csv        # Customer-level RFM metrics & segments
│       ├── sales_forecast_2015.csv   # 12-month SARIMA 2015 revenue forecast
│       ├── forecast_model_metrics.csv# Chronological 2014 backtest metrics
│       ├── pipeline_summary.json     # Reconciled KPI & analytics summary
│       └── superstore_analytics.db   # SQLite Star Schema analytical warehouse
├── images/                           # High-DPI EDA, RFM, forecasting & Power BI screenshots
├── notebooks/
│   ├── 01_data_understanding.ipynb
│   ├── 02_data_cleaning.ipynb
│   ├── 03_exploratory_analysis.ipynb
│   ├── 04_customer_segmentation.ipynb
│   ├── 05_product_profitability.ipynb
│   ├── 06_sales_forecasting.ipynb
│   └── 07_business_recommendations.ipynb
├── reports/
│   ├── data_quality_report.md        # Completeness, duplicates & structural audit
│   ├── business_insights.md          # Evidence-backed findings & recommendations
│   └── validation_and_dax.md         # Cross-platform reconciliation, DAX & limitations
├── sql/
│   ├── schema.sql                    # Star Schema DDL & analytical view
│   ├── data_quality.sql              # 5 integrity & completeness checks
│   ├── sales_analysis.sql            # 10 executive, product, geo & discount queries
│   └── customer_analysis.sql         # 5 customer & RFM segmentation queries
├── src/
│   ├── data_loader.py                # Raw/processed/SQLite loaders & data dictionary
│   ├── data_cleaning.py              # Deterministic cleaning & quality audit
│   ├── feature_engineering.py        # Calendar, shipping, margin & discount bands
│   ├── customer_analysis.py          # RFM scoring, segmentation & Pareto concentration
│   ├── profitability_analysis.py     # KPIs, category/SKU/geo/discount rollups
│   ├── forecasting.py                # Chronological forecasting & loss-risk classifier
│   ├── database.py                   # SQLite Star Schema loader
│   ├── run_pipeline.py               # End-to-end batch orchestrator
│   └── verify_sql.py                 # Automated SQL runner & reconciliation validator
├── tests/
│   └── test_data.py                  # Automated pytest suite (data, SQL, ML, Streamlit)
├── Dataset link.txt
├── requirements.txt
├── .gitignore
├── LICENSE
└── README.md
```

---

## 5. Key Headline Results & Visual Showcase

| Metric | Value |
|---|---:|
| **Total Sales Revenue** | `$12,642,501.91` |
| **Total Net Profit** | `$1,467,457.29` |
| **Overall Profit Margin** | `11.61%` |
| **Distinct Orders (`Order ID`)** | `25,035` (`25,753` customer-order pairs) |
| **Total Units Sold** | `178,312` |
| **Average Order Value (AOV)** | `$504.99` |
| **Unique Customers** | `1,590` regional accounts (`795` unique customer names) |
| **Loss-Making Transactions** | `12,544` (`24.46%` of line items) |

### Exploratory Trends & Product Profitability
![Monthly and Yearly Sales Trends](images/eda_monthly_yearly_trends.png)
![Discount Cliff Impact](images/profitability_discount_cliff.png)

### Customer Intelligence (RFM Segmentation)
![RFM Segmentation Overview](images/rfm_segmentation_overview.png)

### Time-Series Forecasting (`2014` Holdout & `2015` Projection)
| Model | 2014 Test MAE | 2014 Test RMSE | 2014 Test MAPE |
|---|---:|---:|---:|
| **`SARIMA(1,1,1)(1,1,0)[12]`** | **`$40,765.85`** | **`$56,071.11`** | **`9.51%`** |
| Holt-Winters Exponential Smoothing | `$49,016.20` | `$59,264.10` | `13.30%` |
| Seasonal Naive | `$74,509.95` | `$90,875.58` | `19.44%` |
| Moving Average (6M) | `$111,807.94` | `$121,965.54` | `33.14%` |

![Forecast Backtest and 2015 Forecast](images/forecast_backtest_and_2015.png)

### Power BI Desktop Dashboards (`dashboard/business_performance.pbix`)
**Page 1 — Executive Business Performance**  
![Power BI Executive Business Performance](images/powerbi_executive_dashboard.png)

**Page 2 — Customer Intelligence**  
![Power BI Customer Intelligence](images/powerbi_customer_intelligence.png)

**Page 3 — Product & Profitability**  
![Power BI Product & Profitability](images/powerbi_product_profitability.png)

---

## 6. Interactive Streamlit Application (`app/streamlit_app.py`)

The Streamlit application provides six interactive pages backed by global sidebar filters (Order Date Range, Market, Region, Category, Sub-Category, Customer Segment):

1. **Home:** Executive KPIs, monthly trajectory, category and market comparisons.
2. **Sales Analysis:** Monthly/Quarterly/Yearly aggregation toggle, regional & country rankings, fulfillment priorities.
3. **Customer Analysis:** RFM segmentation (toggleable between `Customer ID` and `Customer Name` rollups), Pareto metrics, segment selector, CSV export.
4. **Product Analysis:** Sub-category profitability, discount-band margin erosion, top profitable vs. loss-making products.
5. **Forecasting:** Adjustable 2015 forecast horizon, chronological 2014 holdout benchmark, plus an interactive Deal-Desk Loss-Risk Scorer (`Random Forest` `0.979` ROC-AUC).
6. **Data Explorer:** Full-text filtering, interactive row preview, and CSV export.

> *Note:* Automated verification via `streamlit.testing.v1.AppTest` passed across all 6 pages and empty-filter states. To inspect and capture live screenshots locally in your browser, run the app using the instructions below.

---

## 7. How to Install, Reproduce & Test

### Prerequisites
- Python 3.12+
- Microsoft Power BI Desktop (to open or modify `dashboard/business_performance.pbix` / `.pbip`)

### Setup & Execution
```powershell
# 1. Create and activate virtual environment (or use existing venv)
python -m venv venv
.\venv\Scripts\Activate.ps1

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run the end-to-end data cleaning, RFM, forecasting & SQLite warehouse pipeline
python -m src.run_pipeline

# 4. Validate all 20 SQL queries & Python-SQL reconciliation
python -m src.verify_sql

# 5. Run the automated test suite (data quality, RFM, SQL, forecasting, Streamlit AppTest)
pytest -v tests/test_data.py

# 6. Launch the interactive Streamlit web application
streamlit run app/streamlit_app.py
```

---

## 8. Key Commercial Insights & Limitations

1. **Discount Governance (`>20%` Guardrail):** Transactions discounted above `20%` (`11,328` rows) suffer `-$814,682` combined net loss (`76.2%` loss rate at `21%–40%` and `98.4%` loss rate above `40%`).
2. **`Tables` Sub-Category & Country Loss Clusters:** `Tables` lost `-$64,083` (`-8.46%` margin), while Turkey (`-$98,447`, `60%` avg discount) and Nigeria (`-$80,751`, `70%` avg discount) represent concentrated discounting drains.
3. **Pareto Retention:** `Champions` (`21.6%` of accounts) generate `43.0%` of revenue, while `268` `At Risk` accounts represent `$2.17M` in historical revenue suitable for win-back outreach.
4. **Limitations:** Observational correlations do not establish isolated discount causality; dual regional `Customer ID`s split each individual (`795` names into `1,590` IDs); univariate SARIMA excludes external promotions or macro changes. See [reports/business_insights.md](reports/business_insights.md), [reports/data_quality_report.md](reports/data_quality_report.md), and [reports/validation_and_dax.md](reports/validation_and_dax.md) for full details.

---

## 9. Dataset Attribution & License

- **Dataset Source:** [Global Superstore Dataset – Kaggle (`apoorvaappz/global-super-store-dataset`)](https://www.kaggle.com/datasets/apoorvaappz/global-super-store-dataset) (referenced in `Dataset link.txt`).
- **Redistribution Notice:** Verify Kaggle dataset licensing terms before redistributing raw CSV files in a public repository (uncomment `data/raw/*.csv` in `.gitignore` if keeping the repository code-only).
- **Code License:** Released under the [MIT License](LICENSE).
