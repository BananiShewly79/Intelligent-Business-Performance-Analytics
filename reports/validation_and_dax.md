# Power BI Semantic Model, DAX Measures & Validation Report

## 1. Power BI Semantic Model Architecture

- **Deliverables:**
  - `dashboard/business_performance.pbix` (Standalone Power BI Desktop report with imported data)
  - `dashboard/business_performance.pbip` + `business_performance.SemanticModel/model.bim` (TMSL) + `business_performance.Report/report.json` (PBIR-Legacy JSON)
- **Model Tables:**
  - `Sales` (`51,290` transaction line items imported from `data/processed/cleaned_superstore.csv`)
  - `CustomerRFM` (`1,590` customer RFM profiles imported from `data/processed/superstore_rfm.csv`)
  - `DateTable` (Calculated DAX calendar table spanning `2011-01-01` to `2014-12-31`)
  - `Forecast2015` (`12` monthly SARIMA forecasts imported from `data/processed/sales_forecast_2015.csv`)
- **Relationships:**
  - `Sales[Order Date]` `* : 1` `DateTable[Date]`
  - `Sales[Customer ID]` `* : 1` `CustomerRFM[Customer ID]`

---

## 2. Core DAX Measures

### Sales & Profitability Measures (`Sales` table)
```dax
Total Sales = SUM(Sales[Sales])

Total Profit = SUM(Sales[Profit])

Total Quantity = SUM(Sales[Quantity])

Total Orders = DISTINCTCOUNT(Sales[Order ID])

Total Customer Orders = DISTINCTCOUNT(Sales[Customer Order Key])

Average Order Value = DIVIDE([Total Sales], [Total Orders], 0)

Profit Margin = DIVIDE([Total Profit], [Total Sales], 0)

Average Discount = AVERAGE(Sales[Discount])

Total Shipping Cost = SUM(Sales[Shipping Cost])

Loss-Making Lines = CALCULATE(COUNTROWS(Sales), Sales[Profit] < 0)

Loss-Making Rate = DIVIDE([Loss-Making Lines], COUNTROWS(Sales), 0)

Unique Customers = DISTINCTCOUNT(Sales[Customer ID])

Unique Customer Names = DISTINCTCOUNT(Sales[Customer Name])

Unique Products = DISTINCTCOUNT(Sales[Product Name])

YoY Sales Growth =
VAR PrevYear = CALCULATE([Total Sales], SAMEPERIODLASTYEAR(DateTable[Date]))
RETURN DIVIDE([Total Sales] - PrevYear, PrevYear, BLANK())
```

### Customer Intelligence Measures (`CustomerRFM` table)
```dax
RFM Customers = COUNTROWS(CustomerRFM)

RFM Total Revenue = SUM(CustomerRFM[Monetary])

RFM Avg Frequency = AVERAGE(CustomerRFM[Frequency])

RFM Avg Recency = AVERAGE(CustomerRFM[Recency])

RFM Avg Spend = AVERAGE(CustomerRFM[Monetary])
```

---

## 3. Cross-Platform Reconciliation Matrix

| Metric | Python (`src`) | SQLite (`sql`) | Power BI (`pbix`) | Status |
|---|---:|---:|---:|---|
| Total Sales | `$12,642,501.91` | `$12,642,501.91` | `$12,642,502` (rounded display) | Reconciled |
| Total Profit | `$1,467,457.29` | `$1,467,457.29` | `$1,467,457` (rounded display) | Reconciled |
| Profit Margin | `11.61%` | `11.61%` | `11.61%` | Reconciled |
| Total Orders (`Order ID`) | `25,035` | `25,035` | `25,035` | Reconciled |
| Total Quantity | `178,312` | `178,312` | `178,312` | Reconciled |
| Average Order Value | `$504.99` | `$504.99` | `$504.99` | Reconciled |
| Unique Customer IDs | `1,590` | `1,590` | `1,590` | Reconciled |
| Unique Customer Names | `795` | `795` | `795` | Reconciled |
| Loss-Making Lines (`Profit < 0`) | `12,544` (`24.46%`) | `12,544` | `12,544` (`24.5%`) | Reconciled |

---

## 4. Known Analytical & Technical Limitations

1. **Dual Regional Customer IDs:** Each of the `795` unique `Customer Name` entities carries `2` distinct `Customer ID` accounts across major vs emerging markets (`1,590` total accounts). Customer Intelligence supports toggling between account-level (`Customer ID`) and person-level (`Customer Name`) rollups in Streamlit.
2. **Cross-Customer `Order ID` Collisions:** `25,035` distinct `Order ID` values map to `25,753` distinct `(Order ID, Customer ID)` pairs. Headline BI order counts follow `DISTINCTCOUNT(Order ID)` (`25,035`) while `customer_order_key` preserves exact customer-order uniqueness.
3. **Observational Discount Correlation:** Negative correlation (`r = -0.847`) between discount rate and profit margin demonstrates strong historical association but does not isolate causal elasticity from clearance or regional pricing effects.
4. **Univariate Forecasting Horizon:** Monthly SARIMA (`9.51%` 2014 backtest MAPE) extrapolates historical trend and 12-month seasonality (`48` observations) without future macroeconomic or promotional inputs.
5. **Local File Paths in `.pbip` Power Query:** The `.pbip` M partitions point to the workspace path (`E:\Intelligent-Business-Performance-Analytics\data\processed\...`). The compiled `.pbix` embeds imported data directly; if refreshing `.pbip` on another machine, update the CSV source paths in `business_performance.SemanticModel/model.bim` (or Power BI Desktop Data Source Settings).
