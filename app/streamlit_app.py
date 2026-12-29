"""Interactive Streamlit Business Performance & Profitability Analytics Platform."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.customer_analysis import (  # noqa: E402
    calculate_rfm,
    compute_customer_concentration,
    summarize_rfm_segments,
)
from src.data_cleaning import clean_superstore_data  # noqa: E402
from src.data_loader import PROCESSED_DATA_PATH, load_cleaned_data, load_raw_data  # noqa: E402
from src.feature_engineering import engineer_features  # noqa: E402
from src.forecasting import (  # noqa: E402
    run_sales_forecasting_pipeline,
    train_loss_risk_classifier,
)
from src.profitability_analysis import (  # noqa: E402
    analyze_category_profitability,
    analyze_discount_impact,
    analyze_geographic_performance,
    analyze_product_profitability,
    compute_executive_kpis,
)

FONT_FAMILY = '"Times New Roman", Times, Georgia, serif'
PLOTLY_FONT = "Times New Roman, Times, serif"

PALETTE = {
    "navy": "#1B4965",
    "navy_dark": "#123449",
    "slate": "#457B9D",
    "emerald": "#1F7A5C",
    "crimson": "#B23A32",
    "amber": "#C68B2C",
    "ink": "#18222F",
    "muted": "#4A5568",
    "grid": "#E2E8F0",
    "surface": "#FFFFFF",
    "bg": "#F7F8FB",
    "sidebar": "#EBF0F7",
}

CHART_DISCRETE = [
    "#1B4965",
    "#1F7A5C",
    "#C68B2C",
    "#457B9D",
    "#B23A32",
    "#5C8D89",
    "#7F5539",
    "#64748B",
]

MARGIN_COLOR_SCALE = ["#B23A32", "#E07A5F", "#E9C46A", "#52B788", "#1F7A5C"]
LOSS_COLOR_SCALE = ["#FDE8E8", "#E07A5F", "#B23A32", "#7F1D1D"]

st.set_page_config(
    page_title="Intelligent Business Performance Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    /* Global Times New Roman typography while preserving Streamlit Material icon fonts */
    html, body, .stApp,
    [data-testid="stAppViewContainer"],
    [data-testid="stSidebar"],
    [data-testid="stMarkdownContainer"],
    [data-testid="stMetricLabel"],
    [data-testid="stMetricValue"],
    [data-testid="stMetricDelta"],
    [data-testid="stDataFrame"],
    [data-testid="stCaptionContainer"],
    h1, h2, h3, h4, h5, h6, p, label, input, textarea, select, button, li, td, th,
    .stRadio label, .stSelectbox label, .stMultiSelect label, .stSlider label,
    .stTextInput label, .stNumberInput label, .stDateInput label {
        font-family: "Times New Roman", Times, Georgia, serif !important;
    }

    /* Preserve Material Symbols / icon glyphs */
    [data-testid="stIconMaterial"],
    .material-symbols-rounded,
    .material-icons {
        font-family: "Material Symbols Rounded", "Material Icons", sans-serif !important;
    }

    .stApp {
        background-color: #F7F8FB;
        color: #18222F;
    }

    .block-container {
        padding-top: 1.5rem;
        padding-bottom: 2.25rem;
    }

    /* Executive Headings */
    h1 {
        color: #123449 !important;
        font-weight: 700 !important;
        letter-spacing: -0.01em;
        border-bottom: 2px solid #1B4965;
        padding-bottom: 0.45rem;
        margin-bottom: 0.6rem;
    }

    h2, h3 {
        color: #1B4965 !important;
        font-weight: 700 !important;
    }

    /* Sidebar Styling */
    section[data-testid="stSidebar"] {
        background-color: #EBF0F7 !important;
        border-right: 1px solid #CBD5E1;
    }

    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3 {
        color: #123449 !important;
        border-bottom: none;
    }

    /* Executive KPI Metric Cards */
    div[data-testid="stMetric"] {
        background-color: #FFFFFF;
        border: 1px solid #DCE3EE;
        border-top: 3px solid #1B4965;
        border-radius: 8px;
        padding: 0.85rem 1rem;
        box-shadow: 0 2px 6px rgba(18, 52, 73, 0.06);
    }

    div[data-testid="stMetricLabel"] p {
        color: #4A5568 !important;
        font-size: 0.92rem !important;
        font-weight: 600 !important;
    }

    div[data-testid="stMetricValue"] {
        color: #123449 !important;
        font-weight: 700 !important;
    }

    /* Buttons & Download Controls */
    .stButton > button,
    .stDownloadButton > button,
    [data-testid="stFormSubmitButton"] > button {
        background-color: #1B4965 !important;
        color: #FFFFFF !important;
        border: 1px solid #123449 !important;
        border-radius: 6px !important;
        font-family: "Times New Roman", Times, Georgia, serif !important;
        font-weight: 600 !important;
        padding: 0.45rem 1.1rem !important;
    }

    .stButton > button:hover,
    .stDownloadButton > button:hover,
    [data-testid="stFormSubmitButton"] > button:hover {
        background-color: #123449 !important;
        border-color: #0B2230 !important;
    }

    /* Multiselect tags matching executive navy */
    span[data-baseweb="tag"] {
        background-color: #1B4965 !important;
        color: #FFFFFF !important;
        font-family: "Times New Roman", Times, serif !important;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def _style_plotly_fig(fig: go.Figure) -> go.Figure:
    """Apply consistent Times New Roman typography and executive colors to Plotly charts."""
    fig.update_layout(
        font=dict(family=PLOTLY_FONT, size=13, color=PALETTE["ink"]),
        title=dict(font=dict(family=PLOTLY_FONT, size=17, color=PALETTE["navy_dark"]), x=0.01),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor=PALETTE["surface"],
        hoverlabel=dict(font=dict(family=PLOTLY_FONT, size=12)),
        legend=dict(
            font=dict(family=PLOTLY_FONT, size=12, color=PALETTE["ink"]),
            bgcolor="rgba(255,255,255,0.85)",
            bordercolor=PALETTE["grid"],
            borderwidth=1,
        ),
        margin=dict(t=52, l=48, r=24, b=44),
    )
    fig.update_xaxes(
        showgrid=True,
        gridcolor=PALETTE["grid"],
        linecolor="#CBD5E1",
        tickfont=dict(family=PLOTLY_FONT, size=12, color=PALETTE["ink"]),
        title_font=dict(family=PLOTLY_FONT, size=13, color=PALETTE["navy_dark"]),
    )
    fig.update_yaxes(
        showgrid=True,
        gridcolor=PALETTE["grid"],
        linecolor="#CBD5E1",
        tickfont=dict(family=PLOTLY_FONT, size=12, color=PALETTE["ink"]),
        title_font=dict(family=PLOTLY_FONT, size=13, color=PALETTE["navy_dark"]),
    )
    return fig


@st.cache_data(show_spinner="Loading analytics dataset...")
def get_dataset() -> pd.DataFrame:
    """Load cleaned dataset, or build it dynamically from raw CSV if absent."""
    if PROCESSED_DATA_PATH.exists():
        return load_cleaned_data(PROCESSED_DATA_PATH)
    raw = load_raw_data()
    cleaned, _ = clean_superstore_data(raw)
    return engineer_features(cleaned)


@st.cache_data(show_spinner="Running time-series forecasting models...")
def get_forecast_bundle(df_hash_key: int, forecast_horizon: int) -> dict:
    """Cache forecasting pipeline results keyed by dataset size and horizon."""
    df = get_dataset()
    return run_sales_forecasting_pipeline(
        df, test_months=12, forecast_horizon=forecast_horizon
    )


@st.cache_resource(show_spinner="Training transaction loss-risk classifier...")
def get_loss_classifier():
    """Train and cache chronological transaction loss-risk classifier."""
    return train_loss_risk_classifier(get_dataset())


def render_empty_warning() -> None:
    """Display friendly guidance when active filters return zero rows."""
    st.warning(
        "No transactions match the current sidebar filter selection. "
        "Please widen the date range or re-enable selected Markets, Categories, or Segments."
    )


def render_kpi_row(kpis: dict) -> None:
    """Display top-level executive KPI cards."""
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Total Sales", f"${kpis['total_sales']:,.0f}")
    c2.metric("Total Profit", f"${kpis['total_profit']:,.0f}")
    c3.metric("Profit Margin", f"{kpis['profit_margin_pct']:.2f}%")
    c4.metric("Total Orders", f"{kpis['total_orders']:,}")
    c5.metric("Avg Order Value", f"${kpis['avg_order_value']:,.2f}")
    c6.metric("Loss-Making Lines", f"{kpis['loss_making_pct']:.1f}%")


def apply_sidebar_filters(df: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    """Build sidebar navigation and global filters, returning filtered DataFrame & page."""
    st.sidebar.title("📊 Business Analytics")
    page = st.sidebar.radio(
        "Navigation",
        [
            "Home",
            "Sales Analysis",
            "Customer Analysis",
            "Product Analysis",
            "Forecasting",
            "Data Explorer",
        ],
    )

    st.sidebar.markdown("---")
    st.sidebar.subheader("Global Filters")

    min_date = df["Order Date"].min().date()
    max_date = df["Order Date"].max().date()
    date_sel = st.sidebar.date_input(
        "Order Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

    if isinstance(date_sel, (tuple, list)) and len(date_sel) == 2:
        start_dt, end_dt = pd.Timestamp(date_sel[0]), pd.Timestamp(date_sel[1])
    elif isinstance(date_sel, (tuple, list)) and len(date_sel) == 1:
        start_dt = end_dt = pd.Timestamp(date_sel[0])
    else:
        start_dt = end_dt = pd.Timestamp(date_sel)

    markets = sorted(df["Market"].dropna().unique().tolist())
    sel_markets = st.sidebar.multiselect("Market", options=markets, default=markets)

    regions_pool = (
        df[df["Market"].isin(sel_markets)]["Region"].dropna().unique().tolist()
        if sel_markets
        else df["Region"].dropna().unique().tolist()
    )
    regions = sorted(regions_pool)
    sel_regions = st.sidebar.multiselect("Region", options=regions, default=regions)

    categories = sorted(df["Category"].dropna().unique().tolist())
    sel_categories = st.sidebar.multiselect("Category", options=categories, default=categories)

    subcats_pool = (
        df[df["Category"].isin(sel_categories)]["Sub-Category"].dropna().unique().tolist()
        if sel_categories
        else df["Sub-Category"].dropna().unique().tolist()
    )
    subcats = sorted(subcats_pool)
    sel_subcats = st.sidebar.multiselect("Sub-Category", options=subcats, default=subcats)

    segments = sorted(df["Segment"].dropna().unique().tolist())
    sel_segments = st.sidebar.multiselect("Customer Segment", options=segments, default=segments)

    mask = (
        (df["Order Date"] >= start_dt)
        & (df["Order Date"] <= end_dt)
        & (df["Market"].isin(sel_markets))
        & (df["Region"].isin(sel_regions))
        & (df["Category"].isin(sel_categories))
        & (df["Sub-Category"].isin(sel_subcats))
        & (df["Segment"].isin(sel_segments))
    )
    filtered = df.loc[mask].copy()
    st.sidebar.markdown("---")
    st.sidebar.caption(
        f"Showing **{len(filtered):,}** of **{len(df):,}** line items "
        f"({filtered['Order ID'].nunique():,} orders)."
    )
    return filtered, page


def page_home(filtered: pd.DataFrame) -> None:
    """Render Executive Overview page."""
    st.title("Intelligent Business Performance & Profitability Analytics")
    st.caption(
        "End-to-end commercial intelligence across global retail operations, customer RFM "
        "segmentation, discount margin erosion, and SARIMA revenue forecasting."
    )

    if filtered.empty:
        render_empty_warning()
        return

    kpis = compute_executive_kpis(filtered)
    render_kpi_row(kpis)

    st.markdown("---")
    col_left, col_right = st.columns((1.35, 1))

    monthly = (
        filtered.assign(Month=filtered["Order Date"].dt.to_period("M").dt.to_timestamp())
        .groupby("Month", as_index=False)[["Sales", "Profit"]]
        .sum()
    )
    fig_trend = go.Figure()
    fig_trend.add_trace(
        go.Scatter(
            x=monthly["Month"],
            y=monthly["Sales"],
            mode="lines+markers",
            name="Sales",
            line=dict(color=PALETTE["navy"], width=2.6),
            marker=dict(size=5),
        )
    )
    fig_trend.add_trace(
        go.Scatter(
            x=monthly["Month"],
            y=monthly["Profit"],
            mode="lines",
            name="Profit",
            line=dict(color=PALETTE["emerald"], width=2.3),
        )
    )
    fig_trend.update_layout(
        title="Monthly Revenue & Profit Trajectory",
        yaxis_title="USD ($)",
        hovermode="x unified",
        height=400,
    )
    col_left.plotly_chart(_style_plotly_fig(fig_trend), width="stretch")

    cat_df, _ = analyze_category_profitability(filtered)
    fig_cat = px.bar(
        cat_df,
        x="Category",
        y=["Total_Sales", "Total_Profit"],
        barmode="group",
        title="Sales & Profit by Product Category",
        color_discrete_sequence=[PALETTE["navy"], PALETTE["emerald"]],
        height=400,
    )
    fig_cat.update_layout(yaxis_title="USD ($)", legend_title_text="Metric")
    col_right.plotly_chart(_style_plotly_fig(fig_cat), width="stretch")

    mkt_df, _, _ = analyze_geographic_performance(filtered)
    col_m1, col_m2 = st.columns(2)
    fig_mkt = px.bar(
        mkt_df,
        x="Market",
        y="Total_Sales",
        color="Profit_Margin (%)",
        color_continuous_scale=MARGIN_COLOR_SCALE,
        title="Global Market Revenue & Margin (%)",
        height=370,
    )
    col_m1.plotly_chart(_style_plotly_fig(fig_mkt), width="stretch")

    seg_df = (
        filtered.groupby("Segment", as_index=False)[["Sales", "Profit"]]
        .sum()
        .sort_values("Sales", ascending=False)
    )
    fig_seg = px.pie(
        seg_df,
        names="Segment",
        values="Sales",
        hole=0.45,
        title="Revenue Share by Customer Segment",
        color_discrete_sequence=CHART_DISCRETE,
        height=370,
    )
    col_m2.plotly_chart(_style_plotly_fig(fig_seg), width="stretch")


def page_sales_analysis(filtered: pd.DataFrame) -> None:
    """Render Sales & Regional Trends page."""
    st.title("Sales & Regional Performance Analysis")
    if filtered.empty:
        render_empty_warning()
        return

    kpis = compute_executive_kpis(filtered)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Sales Revenue", f"${kpis['total_sales']:,.0f}")
    c2.metric("Total Quantity", f"{kpis['total_quantity']:,}")
    c3.metric("Distinct Orders", f"{kpis['total_orders']:,}")
    c4.metric("Shipping Spend", f"${kpis['total_shipping_cost']:,.0f}")

    granularity = st.radio(
        "Time Aggregation", ["Monthly", "Quarterly", "Yearly"], horizontal=True
    )
    work = filtered.copy()
    if granularity == "Monthly":
        work["Period"] = work["Order Date"].dt.to_period("M").dt.to_timestamp()
    elif granularity == "Quarterly":
        work["Period"] = work["Order Date"].dt.to_period("Q").dt.to_timestamp()
    else:
        work["Period"] = work["Order Year"].astype(str)

    ts = (
        work.groupby("Period", as_index=False)
        .agg(Sales=("Sales", "sum"), Profit=("Profit", "sum"), Orders=("Order ID", "nunique"))
        .sort_values("Period")
    )
    ts["Profit Margin (%)"] = np.where(ts["Sales"] > 0, ts["Profit"] / ts["Sales"] * 100.0, 0.0)

    fig_ts = px.line(
        ts,
        x="Period",
        y=["Sales", "Profit"],
        markers=True,
        title=f"{granularity} Sales & Profit Performance",
        color_discrete_sequence=[PALETTE["navy"], PALETTE["emerald"]],
        height=400,
    )
    st.plotly_chart(_style_plotly_fig(fig_ts), width="stretch")

    col1, col2 = st.columns(2)
    _, reg_df, ctry_df = analyze_geographic_performance(filtered)
    reg_df["Label"] = reg_df["Market"] + " | " + reg_df["Region"]
    fig_reg = px.bar(
        reg_df.sort_values("Total_Profit"),
        x="Total_Profit",
        y="Label",
        color="Profit_Margin (%)",
        color_continuous_scale=MARGIN_COLOR_SCALE,
        orientation="h",
        title="Regional Profit & Margin Performance",
        height=480,
    )
    col1.plotly_chart(_style_plotly_fig(fig_reg), width="stretch")

    fig_ctry = px.bar(
        ctry_df.head(15).sort_values("Total_Sales"),
        x="Total_Sales",
        y="Country",
        color="Profit_Margin (%)",
        color_continuous_scale=MARGIN_COLOR_SCALE,
        orientation="h",
        title="Top 15 Countries by Sales Revenue",
        height=480,
    )
    col2.plotly_chart(_style_plotly_fig(fig_ctry), width="stretch")

    st.subheader("Fulfillment & Order Priority Breakdown")
    ship_df = (
        filtered.groupby(["Ship Mode", "Order Priority"], as_index=False)
        .agg(Orders=("Order ID", "nunique"), Avg_Shipping_Days=("Shipping Days", "mean"), Sales=("Sales", "sum"))
    )
    st.dataframe(ship_df.sort_values("Sales", ascending=False), width="stretch", hide_index=True)


def page_customer_analysis(filtered: pd.DataFrame) -> None:
    """Render Customer Intelligence & RFM Segmentation page."""
    st.title("Customer Intelligence & RFM Segmentation")
    if filtered.empty:
        render_empty_warning()
        return

    entity_mode = st.radio(
        "Customer Grouping Granularity",
        ["Customer ID (Regional Accounts)", "Customer Name (Global Person Rollup)"],
        horizontal=True,
    )
    cust_col = "Customer ID" if entity_mode.startswith("Customer ID") else "Customer Name"
    rfm_df = calculate_rfm(filtered, customer_col=cust_col)
    seg_summary = summarize_rfm_segments(rfm_df)
    conc = compute_customer_concentration(rfm_df)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Unique Customers", f"{conc['total_customers']:,}")
    c2.metric("Top 10% Revenue Share", f"{conc['top_10_pct_revenue_share']:.1f}%")
    c3.metric("Top 20% Revenue Share", f"{conc['top_20_pct_revenue_share']:.1f}%")
    c4.metric("Median Customer Spend", f"${rfm_df['Monetary'].median():,.0f}")

    st.info(
        "RFM segmentation groups customers by historical Recency, Frequency, and Monetary "
        "spend to guide retention and loyalty campaigns; it is descriptive rather than predictive."
    )

    col1, col2 = st.columns(2)
    seg_sorted = seg_summary.sort_values("Total_Sales")
    fig_seg = px.bar(
        seg_sorted,
        x="Total_Sales",
        y="RFM_Segment",
        color="Customers",
        color_continuous_scale=["#9BB7CE", PALETTE["slate"], PALETTE["navy"]],
        orientation="h",
        title="RFM Segment Revenue & Customer Count",
        height=420,
        text=seg_sorted["Revenue_Share (%)"].map(lambda v: f"{v:.1f}%"),
    )
    col1.plotly_chart(_style_plotly_fig(fig_seg), width="stretch")

    fig_scatter = px.scatter(
        rfm_df,
        x="Recency",
        y="Monetary",
        color="RFM_Segment",
        size="Frequency",
        color_discrete_sequence=CHART_DISCRETE,
        hover_data=[cust_col, "Segment", "Primary Market", "RFM_Code"],
        title="Customer RFM Distribution (Recency vs Monetary Spend)",
        height=420,
    )
    col2.plotly_chart(_style_plotly_fig(fig_scatter), width="stretch")

    avail_segments = seg_summary["RFM_Segment"].tolist()
    chosen_rfm = st.multiselect(
        "Inspect Specific RFM Segments", options=avail_segments, default=avail_segments
    )
    rfm_view = rfm_df[rfm_df["RFM_Segment"].isin(chosen_rfm)]

    st.subheader("RFM Segment Summary Table")
    st.dataframe(seg_summary, width="stretch", hide_index=True)

    st.subheader("Top Customers in Selected RFM Segments")
    st.dataframe(rfm_view.head(25), width="stretch", hide_index=True)
    st.download_button(
        "Download RFM Customer Table (CSV)",
        data=rfm_view.to_csv(index=False).encode("utf-8"),
        file_name="rfm_customer_segments.csv",
        mime="text/csv",
    )


def page_product_analysis(filtered: pd.DataFrame) -> None:
    """Render Product Profitability & Discount Impact page."""
    st.title("Product Profitability & Discount Erosion Analysis")
    if filtered.empty:
        render_empty_warning()
        return

    _, subcat_df = analyze_category_profitability(filtered)
    prod_df = analyze_product_profitability(filtered)
    disc_df, corr_stats = analyze_discount_impact(filtered)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Unique Products", f"{filtered['Product Name'].nunique():,}")
    c2.metric("Avg Discount", f"{filtered['Discount'].mean() * 100:.2f}%")
    c3.metric("Discount-Margin Corr (r)", f"{corr_stats['pearson_r_discount_margin']:.3f}")
    loss_skus = int((prod_df["Total_Profit"] < 0).sum())
    c4.metric("Net Loss-Making Products", f"{loss_skus:,}")

    col1, col2 = st.columns(2)
    fig_sub = px.bar(
        subcat_df.sort_values("Total_Profit"),
        x="Total_Profit",
        y="Sub-Category",
        color="Profit_Margin (%)",
        color_continuous_scale=MARGIN_COLOR_SCALE,
        orientation="h",
        title="Sub-Category Profit & Margin (%)",
        height=470,
    )
    col1.plotly_chart(_style_plotly_fig(fig_sub), width="stretch")

    fig_disc = px.bar(
        disc_df,
        x="Discount Band",
        y="Total_Profit",
        color="Loss_Rate (%)",
        color_continuous_scale=LOSS_COLOR_SCALE,
        title="Net Profit & Loss Rate by Discount Band",
        height=470,
        text=disc_df["Profit_Margin (%)"].map(lambda v: f"{v:.1f}% margin"),
    )
    col2.plotly_chart(_style_plotly_fig(fig_disc), width="stretch")

    st.caption(
        "Note: Discount-profitability correlations reflect observational associations in historical "
        "transactions (discounts often accompany clearance or competitive promos) rather than isolated causality."
    )

    col_top, col_bot = st.columns(2)
    col_top.subheader("Top 10 Most Profitable Products")
    col_top.dataframe(
        prod_df.nlargest(10, "Total_Profit")[
            ["Product Name", "Category", "Sub-Category", "Total_Sales", "Total_Profit", "Profit_Margin (%)"]
        ],
        width="stretch",
        hide_index=True,
    )

    col_bot.subheader("Top 10 Loss-Making Products")
    col_bot.dataframe(
        prod_df.nsmallest(10, "Total_Profit")[
            ["Product Name", "Category", "Sub-Category", "Total_Sales", "Total_Profit", "Avg_Discount (%)"]
        ],
        width="stretch",
        hide_index=True,
    )


def page_forecasting(full_df: pd.DataFrame) -> None:
    """Render Forecasting & Loss-Risk Scorer page."""
    st.title("Sales Forecasting & Transaction Loss-Risk Analytics")
    st.caption(
        "Forecasting models run on the complete chronological monthly history (2011-2014) "
        "to preserve seasonal continuity without leakage."
    )

    horizon = st.slider("Forecast Horizon (Months into 2015)", min_value=3, max_value=18, value=12)
    fc_bundle = get_forecast_bundle(len(full_df), horizon)

    best_model = fc_bundle["best_model"]
    best_row = fc_bundle["metrics"].iloc[0]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Selected Model", best_model)
    c2.metric("2014 Test MAPE", f"{best_row['MAPE (%)']:.2f}%")
    c3.metric("2014 Test RMSE", f"${best_row['RMSE']:,.0f}")
    c4.metric(
        f"Projected {horizon}M Sales",
        f"${fc_bundle['forecast']['Forecast_Sales'].sum():,.0f}",
    )

    col1, col2 = st.columns(2)
    bt = fc_bundle["backtest"]
    fig_bt = go.Figure()
    fig_bt.add_trace(
        go.Scatter(
            x=bt["Month"],
            y=bt["Actual"],
            mode="lines+markers",
            name="Actual 2014",
            line=dict(color=PALETTE["ink"], width=3),
        )
    )
    model_cols = [c for c in bt.columns if c not in ("Month", "Actual")]
    for idx, model_col in enumerate(model_cols):
        fig_bt.add_trace(
            go.Scatter(
                x=bt["Month"],
                y=bt[model_col],
                mode="lines",
                name=model_col,
                line=dict(dash="dash", color=CHART_DISCRETE[idx % len(CHART_DISCRETE)], width=2),
            )
        )
    fig_bt.update_layout(title="2014 Chronological Holdout Backtest", yaxis_title="Sales ($)", height=410)
    col1.plotly_chart(_style_plotly_fig(fig_bt), width="stretch")

    hist = fc_bundle["monthly_history"]
    fcast = fc_bundle["forecast"]
    fig_fc = go.Figure()
    fig_fc.add_trace(
        go.Scatter(
            x=hist["Month"],
            y=hist["Sales"],
            mode="lines",
            name="Historical (2011-2014)",
            line=dict(color=PALETTE["navy"], width=2.4),
        )
    )
    fig_fc.add_trace(
        go.Scatter(
            x=fcast["Month"],
            y=fcast["Forecast_Sales"],
            mode="lines+markers",
            name="Forecast",
            line=dict(color=PALETTE["amber"], width=2.8),
        )
    )
    fig_fc.add_trace(
        go.Scatter(
            x=pd.concat([fcast["Month"], fcast["Month"][::-1]]),
            y=pd.concat([fcast["Upper_95"], fcast["Lower_95"][::-1]]),
            fill="toself",
            fillcolor="rgba(198, 139, 44, 0.18)",
            line=dict(color="rgba(255,255,255,0)"),
            name="95% Confidence Interval",
        )
    )
    fig_fc.update_layout(title="Out-of-Sample Monthly Sales Forecast", yaxis_title="Sales ($)", height=410)
    col2.plotly_chart(_style_plotly_fig(fig_fc), width="stretch")

    st.subheader("Model Benchmark Comparison (2014 Holdout)")
    st.dataframe(fc_bundle["metrics"], width="stretch", hide_index=True)

    st.markdown("---")
    st.subheader("Interactive Deal-Desk Loss-Risk Scorer (Auxiliary Model)")
    st.caption(
        "Trained chronologically on 2011-2013 transactions and validated on 2014 transactions to "
        "estimate whether a transaction configuration risks negative profit."
    )
    clf_res = get_loss_classifier()
    st.dataframe(clf_res["metrics"], width="stretch", hide_index=True)

    with st.form("loss_risk_form"):
        f1, f2, f3, f4 = st.columns(4)
        cat_in = f1.selectbox("Category", sorted(full_df["Category"].unique()))
        sub_opts = sorted(full_df[full_df["Category"] == cat_in]["Sub-Category"].unique())
        sub_in = f2.selectbox("Sub-Category", sub_opts)
        mkt_in = f3.selectbox("Market", sorted(full_df["Market"].unique()))
        seg_in = f4.selectbox("Segment", sorted(full_df["Segment"].unique()))

        g1, g2, g3, g4 = st.columns(4)
        disc_in = g1.slider("Discount", 0.0, 0.85, 0.25, 0.05)
        qty_in = g2.number_input("Quantity", min_value=1, max_value=20, value=3)
        sales_in = g3.number_input("Sales ($)", min_value=5.0, max_value=25000.0, value=350.0)
        ship_in = g4.number_input("Shipping Cost ($)", min_value=0.0, max_value=1000.0, value=25.0)
        submitted = st.form_submit_button("Estimate Transaction Loss Risk")

    if submitted:
        sample = pd.DataFrame(
            [
                {
                    "Category": cat_in,
                    "Sub-Category": sub_in,
                    "Market": mkt_in,
                    "Segment": seg_in,
                    "Ship Mode": "Standard Class",
                    "Order Priority": "Medium",
                    "Discount": float(disc_in),
                    "Quantity": int(qty_in),
                    "Shipping Cost": float(ship_in),
                    "Sales": float(sales_in),
                }
            ]
        )
        prob = float(clf_res["model"].predict_proba(sample)[0, 1])
        if prob >= 0.5:
            st.error(f"High Loss Risk Detected: **{prob * 100:.1f}%** estimated probability of negative profit.")
        else:
            st.success(f"Low Loss Risk: **{prob * 100:.1f}%** estimated probability of negative profit.")


def page_data_explorer(filtered: pd.DataFrame) -> None:
    """Render Interactive Data Explorer page."""
    st.title("Interactive Transaction Data Explorer")
    if filtered.empty:
        render_empty_warning()
        return

    search_term = st.text_input("Search by Order ID, Customer Name, Product Name, or Country")
    view_df = filtered
    if search_term.strip():
        q = search_term.strip()
        mask = (
            view_df["Order ID"].astype(str).str.contains(q, case=False, na=False)
            | view_df["Customer Name"].astype(str).str.contains(q, case=False, na=False)
            | view_df["Product Name"].astype(str).str.contains(q, case=False, na=False)
            | view_df["Country"].astype(str).str.contains(q, case=False, na=False)
        )
        view_df = view_df.loc[mask]

    st.write(f"Matching records: **{len(view_df):,}**")
    max_rows = st.slider("Preview Row Limit", min_value=25, max_value=1000, value=150, step=25)
    display_cols = [
        "Order ID",
        "Order Date",
        "Customer Name",
        "Segment",
        "Market",
        "Region",
        "Country",
        "Category",
        "Sub-Category",
        "Product Name",
        "Sales",
        "Quantity",
        "Discount",
        "Profit",
        "Profit Margin (%)",
    ]
    st.dataframe(view_df[display_cols].head(max_rows), width="stretch", hide_index=True)

    st.download_button(
        "Download Filtered Data (CSV)",
        data=view_df.to_csv(index=False).encode("utf-8"),
        file_name="filtered_superstore_analytics.csv",
        mime="text/csv",
    )


def main() -> None:
    """Run Streamlit application."""
    full_df = get_dataset()
    filtered_df, page = apply_sidebar_filters(full_df)

    if page == "Home":
        page_home(filtered_df)
    elif page == "Sales Analysis":
        page_sales_analysis(filtered_df)
    elif page == "Customer Analysis":
        page_customer_analysis(filtered_df)
    elif page == "Product Analysis":
        page_product_analysis(filtered_df)
    elif page == "Forecasting":
        page_forecasting(full_df)
    elif page == "Data Explorer":
        page_data_explorer(filtered_df)


if __name__ == "__main__":
    main()
