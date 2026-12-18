"""Cart2Insights Interactive E-Commerce Analytics Dashboard (Streamlit + MySQL)."""

import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from database import run_query
from queries import (
    CATEGORIES_LIST_SQL,
    FILTER_OPTIONS_SQL,
    STATES_LIST_SQL,
    build_where_clause,
    category_performance_query,
    customer_repeat_summary_query,
    customer_spending_distribution_query,
    delivery_by_location_query,
    delivery_overview_query,
    delivery_vs_review_query,
    monthly_revenue_trend_query,
    overview_kpis_query,
    payment_mix_query,
    payment_status_sample_query,
    rating_vs_delivery_buckets_query,
    revenue_by_category_query,
    review_distribution_query,
    reviews_by_category_query,
    sales_by_location_query,
    statistical_samples_query,
    top_customers_query,
    top_products_query,
    top_sellers_query,
)
from utils import (
    DEFAULT_BRL_TO_INR,
    THEME_CONTINUOUS,
    THEME_DISCRETE,
    convert_currency_df,
    currency_symbol,
    format_currency,
    format_int,
    render_insight_card,
    render_kpi_card,
    run_category_anova,
    run_delivery_ttest,
    run_payment_chi_square,
    style_plotly_fig,
)

st.set_page_config(
    page_title="CartPulse | E-Commerce Analytics",
    layout="wide",
    initial_sidebar_state="collapsed",
)

if "currency" not in st.session_state:
    st.session_state["currency"] = "BRL"
just_toggled = st.session_state.pop("just_toggled_currency", False)

slide_right_anim = "animation: slideCircleRight 0.45s cubic-bezier(0.22, 1, 0.36, 1) forwards;" if just_toggled else ""
slide_left_anim = "animation: slideCircleLeft 0.45s cubic-bezier(0.22, 1, 0.36, 1) forwards;" if just_toggled else ""
text_to_left_anim = "animation: shiftTextLeft 0.45s cubic-bezier(0.22, 1, 0.36, 1) forwards;" if just_toggled else ""
text_to_right_anim = "animation: shiftTextRight 0.45s cubic-bezier(0.22, 1, 0.36, 1) forwards;" if just_toggled else ""

st.markdown(
    f"""
    <style>
        .block-container {{
            padding-top: 3.25rem;
            padding-bottom: 1.5rem;
        }}
        .st-key-currency_toggle {{
            display: flex;
            justify-content: flex-end;
        }}
        @keyframes slideCircleRight {{
            0%   {{ transform: translateX(0) scale(1); background-color: #b83e48; }}
            50%  {{ transform: translateX(68px) scale(1.08); }}
            100% {{ transform: translateX(136px) scale(1); background-color: #4a4340; }}
        }}
        @keyframes slideCircleLeft {{
            0%   {{ transform: translateX(136px) scale(1); background-color: #4a4340; }}
            50%  {{ transform: translateX(68px) scale(1.08); }}
            100% {{ transform: translateX(0) scale(1); background-color: #b83e48; }}
        }}
        @keyframes shiftTextLeft {{
            0%   {{ transform: translateX(22px); opacity: 0.5; }}
            100% {{ transform: translateX(0); opacity: 1; }}
        }}
        @keyframes shiftTextRight {{
            0%   {{ transform: translateX(-22px); opacity: 0.5; }}
            100% {{ transform: translateX(0); opacity: 1; }}
        }}
        .st-key-currency_toggle button {{
            position: relative;
            background-color: #26201e !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 999px !important;
            padding: 0 !important;
            width: 184px !important;
            min-width: 184px !important;
            height: 48px !important;
            min-height: 48px !important;
            display: inline-flex !important;
            align-items: center !important;
            justify-content: center !important;
            white-space: nowrap !important;
            overflow: hidden !important;
            box-shadow: 0 4px 12px rgba(38, 32, 30, 0.18);
            cursor: pointer;
            transition: transform 0.25s cubic-bezier(0.22, 1, 0.36, 1),
                        box-shadow 0.25s ease,
                        background-color 0.25s ease !important;
        }}
        .st-key-currency_toggle button:hover {{
            background-color: #322a27 !important;
            transform: translateY(-2px);
            box-shadow: 0 8px 18px rgba(184, 62, 72, 0.28);
        }}
        .st-key-currency_toggle button:active {{
            transform: scale(0.96);
        }}
        .st-key-currency_toggle button > div,
        .st-key-currency_toggle button p {{
            color: #ffffff !important;
            font-weight: 700 !important;
            font-size: 14.5px !important;
            margin: 0 !important;
            line-height: 1 !important;
        }}
        .st-key-currency_toggle button[data-testid="stBaseButton-secondary"] > div {{
            padding: 0 16px 0 48px !important;
            {text_to_right_anim}
        }}
        .st-key-currency_toggle button[data-testid="stBaseButton-primary"] > div {{
            padding: 0 48px 0 16px !important;
            {text_to_left_anim}
        }}
        .st-key-currency_toggle button::before {{
            position: absolute;
            top: 6px;
            left: 6px;
            width: 36px;
            height: 36px;
            border-radius: 50%;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            z-index: 2;
            transition: transform 0.42s cubic-bezier(0.22, 1, 0.36, 1),
                        background-color 0.25s ease;
        }}
        .st-key-currency_toggle button[data-testid="stBaseButton-secondary"]::before {{
            content: "₹";
            background-color: #b83e48;
            color: #ffffff;
            font-size: 18px;
            transform: translateX(0);
            {slide_left_anim}
        }}
        .st-key-currency_toggle button[data-testid="stBaseButton-primary"]::before {{
            content: "R$";
            background-color: #4a4340;
            color: #ffffff;
            font-size: 14px;
            transform: translateX(136px);
            {slide_right_anim}
        }}
        /* --- Filters Popover Pill --- */
        [data-testid="stPopover"] > button {{
            background-color: #26201e !important;
            color: #ffffff !important;
            border: 1.5px solid #26201e !important;
            border-radius: 999px !important;
            height: 48px !important;
            padding: 0 18px !important;
            font-weight: 700 !important;
            box-shadow: 0 3px 10px rgba(38, 32, 30, 0.14);
            transition: transform 0.2s ease, box-shadow 0.2s ease, background-color 0.2s ease !important;
        }}
        [data-testid="stPopover"] > button:hover {{
            background-color: #322a27 !important;
            box-shadow: 0 0 0 2px #ffffff, 0 0 0 3.5px #b83e48 !important;
            transform: translateY(-1px);
        }}
        [data-testid="stPopover"] > button * {{
            color: #ffffff !important;
        }}
        /* --- Dark Numbered Pill Tabs (.st-key-nav_pills) --- */
        .st-key-nav_pills [data-testid="stButtonGroup"] > div:last-child {{
            padding: 5px 4px !important;
            gap: 10px !important;
            flex-wrap: wrap !important;
        }}
        .st-key-nav_pills [data-variant="pills"] {{
            background-color: #26201e !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 999px !important;
            padding: 6px 18px 6px 6px !important;
            height: 46px !important;
            min-height: 46px !important;
            display: inline-flex !important;
            align-items: center !important;
            gap: 10px !important;
            cursor: pointer !important;
            box-shadow: 0 2px 6px rgba(38, 32, 30, 0.14) !important;
            transition: transform 0.2s ease, box-shadow 0.25s ease, background-color 0.2s ease !important;
        }}
        .st-key-nav_pills [data-variant="pills"]:hover {{
            background-color: #322a27 !important;
            transform: translateY(-1px);
        }}
        .st-key-nav_pills [data-variant="pills"] * {{
            color: #ffffff !important;
            font-weight: 700 !important;
            font-size: 14.5px !important;
            line-height: 1 !important;
        }}
        .st-key-nav_pills [data-variant="pills"]::before {{
            width: 34px;
            height: 34px;
            border-radius: 50%;
            display: inline-flex;
            align-items: center;
            justify-content: center;
            font-weight: 700;
            font-size: 14px;
            color: #ffffff;
            background-color: #4a4340;
            flex-shrink: 0;
            transition: background-color 0.25s ease, transform 0.25s ease;
        }}
        .st-key-nav_pills [data-variant="pills"]:nth-child(1)::before {{ content: "1"; }}
        .st-key-nav_pills [data-variant="pills"]:nth-child(2)::before {{ content: "2"; }}
        .st-key-nav_pills [data-variant="pills"]:nth-child(3)::before {{ content: "3"; }}
        .st-key-nav_pills [data-variant="pills"]:nth-child(4)::before {{ content: "4"; }}
        .st-key-nav_pills [data-variant="pills"]:nth-child(5)::before {{ content: "5"; }}
        .st-key-nav_pills [data-variant="pills"]:nth-child(6)::before {{ content: "6"; }}
        .st-key-nav_pills [data-variant="pills"][data-selected],
        .st-key-nav_pills [data-variant="pills"][aria-selected="true"] {{
            background-color: #26201e !important;
            box-shadow: 0 0 0 2px #ffffff, 0 0 0 3.8px #b83e48 !important;
        }}
        .st-key-nav_pills [data-variant="pills"][data-selected]::before,
        .st-key-nav_pills [data-variant="pills"][aria-selected="true"]::before {{
            background-color: #b83e48 !important;
            transform: scale(1.04);
        }}
    </style>
    """,
    unsafe_allow_html=True,
)

# --- Load Filter Bounds & Options ---
bounds = run_query(FILTER_OPTIONS_SQL).iloc[0]
all_states = run_query(STATES_LIST_SQL)["customer_state"].tolist()
all_categories = run_query(CATEGORIES_LIST_SQL)["category"].tolist()

header_col, filter_col, btn_col = st.columns([3.5, 0.85, 1.4], vertical_alignment="center")
with header_col:
    st.title("CartPulse: E-Commerce Analytics")
with filter_col:
    with st.popover("Filters", icon=":material/tune:", width="stretch"):
        st.markdown("**Dashboard Filters**")
        date_range = st.date_input(
            "Purchase Date Range",
            value=(bounds["min_date"], bounds["max_date"]),
            min_value=bounds["min_date"],
            max_value=bounds["max_date"],
        )
        if isinstance(date_range, tuple) and len(date_range) == 2:
            start_dt, end_dt = str(date_range[0]), str(date_range[1])
        else:
            start_dt, end_dt = str(bounds["min_date"]), str(bounds["max_date"])

        selected_states = tuple(st.multiselect("Customer States (All if empty)", options=all_states))
        selected_categories = tuple(st.multiselect("Product Categories (All if empty)", options=all_categories))
        include_canceled = st.checkbox("Include Canceled Orders in Revenue/Sales", value=False)
        st.markdown("**Currency Settings**")
        brl_to_inr_rate = st.number_input(
            "Exchange Rate (1 BRL → INR)",
            min_value=1.0,
            max_value=100.0,
            value=DEFAULT_BRL_TO_INR,
            step=0.25,
        )
with btn_col:
    is_inr = st.session_state["currency"] == "INR"
    btn_label = "Convert to BRL" if is_inr else "Convert to INR"
    btn_type = "primary" if is_inr else "secondary"
    if st.button(
        btn_label,
        key="currency_toggle",
        type=btn_type,
        help="Toggle currency between BRL (R$) and INR (₹)",
    ):
        st.session_state["currency"] = "BRL" if is_inr else "INR"
        st.session_state["just_toggled_currency"] = True
        st.rerun()

currency = st.session_state["currency"]
curr_sym = currency_symbol(currency)

where_sql, params = build_where_clause(
    start_date=start_dt,
    end_date=end_dt,
    states=selected_states,
    categories=selected_categories,
    include_canceled=include_canceled,
)
where_all_status, params_all_status = build_where_clause(
    start_date=start_dt,
    end_date=end_dt,
    states=selected_states,
    categories=selected_categories,
    include_canceled=True,
)

# --- Pill Navigation matching the 6 PDF Sections ---
NAV_SECTIONS = [
    "Business Overview",
    "Sales Analysis",
    "Customer Analysis",
    "Seller & Product Analysis",
    "Delivery Analysis",
    "Customer Experience & Insights",
]
if "active_section" not in st.session_state or st.session_state["active_section"] not in NAV_SECTIONS:
    st.session_state["active_section"] = NAV_SECTIONS[0]
if "nav_pills" not in st.session_state or st.session_state["nav_pills"] not in NAV_SECTIONS:
    st.session_state["nav_pills"] = st.session_state["active_section"]

selected_section = st.pills(
    "Dashboard Section",
    options=NAV_SECTIONS,
    key="nav_pills",
    selection_mode="single",
    label_visibility="collapsed",
)
st.session_state["active_section"] = selected_section or st.session_state["active_section"]
active_section = st.session_state["active_section"]

# ==============================================================================
# SECTION 1: BUSINESS OVERVIEW
# ==============================================================================
if active_section == NAV_SECTIONS[0]:
    st.subheader("1. Business Overview")
    kpi = run_query(overview_kpis_query(where_sql), params).iloc[0]

    row1 = st.columns(3)
    with row1[0]:
        render_kpi_card("Total Revenue", format_currency(float(kpi["total_revenue"]), currency, brl_to_inr_rate), "revenue")
    with row1[1]:
        render_kpi_card("Total Orders", format_int(kpi["total_orders"]), "orders")
    with row1[2]:
        render_kpi_card("Total Customers", format_int(kpi["total_customers"]), "customers")

    row2 = st.columns(3)
    with row2[0]:
        render_kpi_card("Average Order Value", format_currency(float(kpi["avg_order_value"]), currency, brl_to_inr_rate), "aov")
    with row2[1]:
        render_kpi_card("Total Sellers", format_int(kpi["total_sellers"]), "sellers")
    with row2[2]:
        render_kpi_card("Avg Review Score", f"{float(kpi['avg_review_score']):.2f} / 5", "rating")

    col_left, col_right = st.columns(2)

    pay_mix = convert_currency_df(run_query(payment_mix_query(where_sql), params), ["total_payment_value"], currency, brl_to_inr_rate)
    with col_left:
        if not pay_mix.empty:
            fig_pay = px.pie(
                pay_mix,
                names="payment_type",
                values="total_payment_value",
                hole=0.45,
                title=f"Payment Revenue Share by Method ({currency})",
                color_discrete_sequence=THEME_DISCRETE,
            )
            st.plotly_chart(style_plotly_fig(fig_pay), width="stretch")

    monthly_ov = convert_currency_df(run_query(monthly_revenue_trend_query(where_sql), params), ["revenue", "avg_order_value"], currency, brl_to_inr_rate)
    with col_right:
        if not monthly_ov.empty:
            fig_ov_trend = px.line(
                monthly_ov,
                x="order_month",
                y="revenue",
                markers=True,
                title=f"Monthly Gross Revenue Trajectory ({currency})",
                labels={"order_month": "Month", "revenue": f"Revenue ({currency})"},
            )
            fig_ov_trend.update_traces(line_color="#b83e48", marker_color="#26201e", line_width=3)
            st.plotly_chart(style_plotly_fig(fig_ov_trend), width="stretch")

# ==============================================================================
# SECTION 2: SALES ANALYSIS
# ==============================================================================
elif active_section == NAV_SECTIONS[1]:
    st.subheader("2. Sales Analysis")

    monthly_df = convert_currency_df(run_query(monthly_revenue_trend_query(where_sql), params), ["revenue", "avg_order_value"], currency, brl_to_inr_rate)
    if not monthly_df.empty:
        fig_sales = go.Figure()
        fig_sales.add_trace(go.Bar(x=monthly_df["order_month"], y=monthly_df["orders"], name="Orders", yaxis="y2", opacity=0.25, marker_color="#26201e"))
        fig_sales.add_trace(go.Scatter(x=monthly_df["order_month"], y=monthly_df["revenue"], name=f"Revenue ({currency})", mode="lines+markers", line=dict(color="#b83e48", width=3), marker=dict(color="#26201e")))
        fig_sales.update_layout(
            title=f"Monthly Revenue Trend & Order Volume ({currency})",
            yaxis=dict(title=f"Revenue ({currency})"),
            yaxis2=dict(title="Orders", overlaying="y", side="right"),
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        )
        st.plotly_chart(style_plotly_fig(fig_sales), width="stretch")

    s_col1, s_col2 = st.columns(2)
    cat_rev = convert_currency_df(run_query(revenue_by_category_query(where_sql, limit=15), params), ["revenue", "avg_order_value"], currency, brl_to_inr_rate)
    with s_col1:
        if not cat_rev.empty:
            fig_cat = px.bar(
                cat_rev.sort_values("revenue"),
                x="revenue",
                y="category",
                orientation="h",
                color="avg_order_value",
                title=f"Top 15 Categories by Revenue ({currency})",
                labels={"revenue": f"Revenue ({currency})", "category": "", "avg_order_value": f"AOV ({currency})"},
                color_continuous_scale=THEME_CONTINUOUS,
            )
            st.plotly_chart(style_plotly_fig(fig_cat), width="stretch")

    state_sales = convert_currency_df(run_query(sales_by_location_query(where_sql), params), ["revenue", "avg_order_value"], currency, brl_to_inr_rate)
    with s_col2:
        if not state_sales.empty:
            fig_state = px.bar(
                state_sales.head(12),
                x="customer_state",
                y="revenue",
                color="avg_order_value",
                title=f"Sales by Top 12 Customer States ({currency})",
                labels={"customer_state": "State", "revenue": f"Revenue ({currency})", "avg_order_value": f"AOV ({currency})"},
                color_continuous_scale=THEME_CONTINUOUS,
            )
            st.plotly_chart(style_plotly_fig(fig_state), width="stretch")

    st.markdown(f"#### Top-Selling Products ({currency})")
    top_prods = convert_currency_df(run_query(top_products_query(where_sql, limit=15), params), ["product_revenue", "avg_unit_price"], currency, brl_to_inr_rate)
    st.dataframe(top_prods, width="stretch", hide_index=True)

# ==============================================================================
# SECTION 3: CUSTOMER ANALYSIS
# ==============================================================================
elif active_section == NAV_SECTIONS[2]:
    st.subheader("3. Customer Analysis")

    repeat_df = convert_currency_df(run_query(customer_repeat_summary_query(where_sql), params), ["total_revenue", "avg_customer_spending"], currency, brl_to_inr_rate)
    cust_loc = run_query(sales_by_location_query(where_sql), params)
    cust_spend = convert_currency_df(run_query(customer_spending_distribution_query(where_sql), params), ["customer_spending"], currency, brl_to_inr_rate)

    c_col1, c_col2 = st.columns(2)
    with c_col1:
        if not cust_loc.empty:
            fig_cdist = px.bar(
                cust_loc.sort_values("unique_customers", ascending=False).head(12),
                x="customer_state",
                y="unique_customers",
                color="unique_customers",
                title="Customer Distribution Across Top 12 States",
                labels={"customer_state": "State", "unique_customers": "Unique Customers"},
                color_continuous_scale=THEME_CONTINUOUS,
            )
            st.plotly_chart(style_plotly_fig(fig_cdist), width="stretch")

    with c_col2:
        if not repeat_df.empty:
            fig_rep = px.bar(
                repeat_df,
                x="customer_type",
                y="avg_customer_spending",
                color="customer_type",
                text="customer_count",
                title=f"Repeat vs. New Customers (Avg Spending in {currency} & Count)",
                labels={"customer_type": "Segment", "avg_customer_spending": f"Avg Spending ({currency})"},
                color_discrete_sequence=["#26201e", "#b83e48"],
            )
            st.plotly_chart(style_plotly_fig(fig_rep), width="stretch")

    if not cust_spend.empty:
        capped_spend = cust_spend["customer_spending"].clip(upper=cust_spend["customer_spending"].quantile(0.98))
        fig_hist = px.histogram(
            capped_spend,
            nbins=45,
            title=f"Customer Spending Distribution ({currency}, capped at 98th percentile)",
            labels={"value": f"Customer Spending ({currency})"},
            color_discrete_sequence=["#b83e48"],
        )
        fig_hist.update_layout(showlegend=False)
        st.plotly_chart(style_plotly_fig(fig_hist), width="stretch")

    st.markdown(f"#### Top Customers by Total Spending ({currency})")
    top_cust_df = convert_currency_df(run_query(top_customers_query(where_sql, limit=15), params), ["total_spending", "avg_order_value"], currency, brl_to_inr_rate)
    st.dataframe(top_cust_df, width="stretch", hide_index=True)

# ==============================================================================
# SECTION 4: SELLER & PRODUCT ANALYSIS
# ==============================================================================
elif active_section == NAV_SECTIONS[3]:
    st.subheader("4. Seller & Product Analysis")

    ctrl1, ctrl2 = st.columns([2, 1], vertical_alignment="bottom")
    with ctrl1:
        min_seller_orders = st.slider("Minimum Orders per Seller", min_value=10, max_value=1500, value=50, step=50)
    with ctrl2:
        seller_sort_by = st.selectbox(
            "Sort Sellers By",
            options=["Revenue", "Order Volume", "Avg Rating (Highest)", "Avg Rating (Lowest)"],
            index=0,
        )

    seller_params = {**params, "min_orders": min_seller_orders}
    top_sellers_raw = convert_currency_df(
        run_query(top_sellers_query(where_sql, min_orders=min_seller_orders, sort_by=seller_sort_by, limit=20), seller_params),
        ["seller_revenue"],
        currency,
        brl_to_inr_rate,
    )
    qualifying_count = int(top_sellers_raw["qualifying_sellers"].iloc[0]) if not top_sellers_raw.empty else 0
    top_sellers = top_sellers_raw.drop(columns=["qualifying_sellers"], errors="ignore")
    st.caption(f"Showing top {len(top_sellers)} of **{qualifying_count:,}** sellers with at least **{min_seller_orders:,}** orders (sorted by {seller_sort_by}).")

    cat_perf_df = convert_currency_df(run_query(category_performance_query(where_sql), params), ["revenue", "avg_order_value"], currency, brl_to_inr_rate)

    sp1, sp2 = st.columns(2)
    with sp1:
        if not top_sellers.empty:
            top_sellers_plot = top_sellers.head(12).copy()
            top_sellers_plot["seller_label"] = top_sellers_plot["seller_id"].str[:8] + " (" + top_sellers_plot["seller_state"] + ")"
            metric_col = "seller_order_count" if seller_sort_by == "Order Volume" else ("avg_seller_rating" if "Rating" in seller_sort_by else "seller_revenue")
            x_label = "Orders" if metric_col == "seller_order_count" else ("Avg Rating" if metric_col == "avg_seller_rating" else f"Seller Revenue ({currency})")
            fig_sel = px.bar(
                top_sellers_plot.iloc[::-1],
                x=metric_col,
                y="seller_label",
                orientation="h",
                color="avg_seller_rating",
                title=f"Top Sellers by {seller_sort_by}",
                labels={metric_col: x_label, "seller_label": "Seller (State)", "avg_seller_rating": "Avg Rating"},
                color_continuous_scale=THEME_CONTINUOUS,
                range_color=[2.5, 5.0],
            )
            st.plotly_chart(style_plotly_fig(fig_sel), width="stretch")

    with sp2:
        if not cat_perf_df.empty:
            fig_cat_scatter = px.scatter(
                cat_perf_df.head(30),
                x="orders",
                y="avg_review_score",
                size="revenue",
                hover_name="category",
                color="avg_order_value",
                title=f"Category Performance: Orders vs. Avg Rating (sized by Revenue in {currency})",
                labels={"orders": "Order Count", "avg_review_score": "Avg Review Score", "avg_order_value": f"AOV ({currency})"},
                color_continuous_scale=THEME_CONTINUOUS,
            )
            st.plotly_chart(style_plotly_fig(fig_cat_scatter), width="stretch")

    st.markdown(f"#### Top Sellers Detail Table ({currency})")
    st.dataframe(top_sellers, width="stretch", hide_index=True)

# ==============================================================================
# SECTION 5: DELIVERY ANALYSIS
# ==============================================================================
elif active_section == NAV_SECTIONS[4]:
    st.subheader("5. Delivery Analysis")

    deliv_kpi = run_query(delivery_overview_query(where_sql), params).iloc[0]
    d1, d2, d3, d4 = st.columns(4)
    with d1:
        render_kpi_card("Delivered Orders", format_int(deliv_kpi["delivered_orders"] or 0), "delivered")
    with d2:
        render_kpi_card("Average Delivery Time", f"{float(deliv_kpi['avg_delivery_days'] or 0):.2f} days", "delivery_time")
    with d3:
        render_kpi_card("On-Time Orders", format_int(deliv_kpi["on_time_orders"] or 0), "on_time")
    with d4:
        render_kpi_card("Delayed Orders (%)", f"{format_int(deliv_kpi['delayed_orders'] or 0)} ({float(deliv_kpi['delay_rate_pct'] or 0):.2f}%)", "delayed")

    deliv_loc = run_query(delivery_by_location_query(where_sql), params)
    deliv_rev = run_query(delivery_vs_review_query(where_sql), params)

    dl1, dl2 = st.columns(2)
    with dl1:
        if not deliv_rev.empty:
            fig_ontime = px.pie(
                deliv_rev,
                names="delivery_status",
                values="reviewed_orders",
                hole=0.45,
                title="On-Time vs. Delayed Orders Share",
                color="delivery_status",
                color_discrete_map={"On Time": "#26201e", "Delayed": "#b83e48"},
            )
            st.plotly_chart(style_plotly_fig(fig_ontime), width="stretch")

    with dl2:
        if not deliv_rev.empty:
            fig_drev = px.bar(
                deliv_rev,
                x="delivery_status",
                y="avg_review_score",
                color="delivery_status",
                text="avg_review_score",
                title="Delivery Delay Impact on Review Score",
                labels={"delivery_status": "Delivery Status", "avg_review_score": "Avg Review Score"},
                color_discrete_map={"On Time": "#26201e", "Delayed": "#b83e48"},
            )
            fig_drev.update_yaxes(range=[0, 5.2])
            st.plotly_chart(style_plotly_fig(fig_drev), width="stretch")

    if not deliv_loc.empty:
        fig_dstate = px.bar(
            deliv_loc.sort_values("delay_rate_pct", ascending=False).head(15),
            x="customer_state",
            y="delay_rate_pct",
            color="avg_delivery_days",
            title="Top 15 States by Delivery Delay Rate (%)",
            labels={"customer_state": "State", "delay_rate_pct": "Delay Rate (%)", "avg_delivery_days": "Avg Days"},
            color_continuous_scale=THEME_CONTINUOUS,
        )
        st.plotly_chart(style_plotly_fig(fig_dstate), width="stretch")

# ==============================================================================
# SECTION 6: CUSTOMER EXPERIENCE, STATISTICAL TESTS & BUSINESS INSIGHTS
# ==============================================================================
elif active_section == NAV_SECTIONS[5]:
    st.subheader("6. Customer Experience, Hypothesis Testing & Business Insights")

    rev_dist = run_query(review_distribution_query(where_sql), params)
    rev_cats = run_query(reviews_by_category_query(where_sql), params)
    deliv_buckets = run_query(rating_vs_delivery_buckets_query(where_sql), params)

    ce1, ce2 = st.columns(2)
    with ce1:
        if not rev_dist.empty:
            fig_rdist = px.bar(
                rev_dist,
                x="review_score",
                y="order_count",
                color="review_score",
                title="Review Score Distribution (1 to 5 Stars)",
                labels={"review_score": "Review Score", "order_count": "Order Count"},
                color_continuous_scale=THEME_CONTINUOUS,
            )
            st.plotly_chart(style_plotly_fig(fig_rdist), width="stretch")

    with ce2:
        if not deliv_buckets.empty:
            fig_buckets = px.line(
                deliv_buckets,
                x="delivery_bucket",
                y="avg_review_score",
                markers=True,
                title="Customer Rating Decay by Delivery Time Bucket",
                labels={"delivery_bucket": "Delivery Duration", "avg_review_score": "Avg Review Score"},
            )
            fig_buckets.update_traces(line_color="#b83e48", marker_color="#26201e", line_width=3)
            fig_buckets.update_yaxes(range=[1, 5])
            st.plotly_chart(style_plotly_fig(fig_buckets), width="stretch")

    if not rev_cats.empty:
        c_best, c_worst = st.columns(2)
        with c_best:
            st.markdown("#### Highest-Rated Categories (min 30 reviews)")
            st.dataframe(rev_cats.head(10), width="stretch", hide_index=True)
        with c_worst:
            st.markdown("#### Lowest-Rated Categories (min 30 reviews)")
            st.dataframe(rev_cats.tail(10).sort_values("avg_review_score"), width="stretch", hide_index=True)

    st.divider()
    st.markdown("### Live Statistical Hypothesis Tests (Computed on Active Filter Selection)")

    stat_df = run_query(statistical_samples_query(where_sql), params)
    pay_stat_df = run_query(payment_status_sample_query(where_all_status), params_all_status)

    ttest_res = run_delivery_ttest(stat_df)
    anova_res = run_category_anova(stat_df)
    chi_res = run_payment_chi_square(pay_stat_df)

    st1, st2, st3 = st.columns(3)
    with st1:
        st.markdown("**1. Independent Two-Sample T-Test**")
        st.caption("Delayed vs. On-Time Review Scores")
        if ttest_res:
            render_kpi_card("Mean Gap (Delayed - On Time)", f"{ttest_res['mean_delayed'] - ttest_res['mean_on_time']:.2f} stars", "delayed")
            st.write(f"- On Time: **{ttest_res['mean_on_time']:.3f}** (n={ttest_res['n_on_time']:,})")
            st.write(f"- Delayed: **{ttest_res['mean_delayed']:.3f}** (n={ttest_res['n_delayed']:,})")
            st.write(f"- Welch $t = {ttest_res['t_stat']:.2f}$, $p = {ttest_res['p_val']:.2e}$")
            st.success("Reject H₀: Delivery delays significantly lower review scores." if ttest_res["p_val"] < 0.05 else "Fail to reject H₀.")
        else:
            st.info("Insufficient data in current filter slice for T-Test.")

    with st2:
        st.markdown("**2. One-Way ANOVA**")
        st.caption("Average Order Value Across Categories")
        if anova_res:
            render_kpi_card("ANOVA F-Statistic", f"{anova_res['f_stat']:.2f}", "aov")
            st.write(f"- Categories tested (≥30 orders): **{anova_res['num_categories']}**")
            st.write(f"- Orders analyzed: **{anova_res['n_orders']:,}**")
            st.write(f"- $p = {anova_res['p_val']:.2e}$, $\\eta^2 = {anova_res['eta_sq']:.4f}$")
            st.success("Reject H₀: AOV differs significantly across categories." if anova_res["p_val"] < 0.05 else "Fail to reject H₀.")
        else:
            st.info("Select at least 2 categories with ≥30 orders for ANOVA.")

    with st3:
        st.markdown("**3. Chi-Square Test of Independence**")
        st.caption("Payment Method vs. Order Status")
        if chi_res:
            render_kpi_card("Chi-Square Statistic", f"{chi_res['chi2']:.2f}", "orders")
            st.write(f"- dof = **{chi_res['dof']}**, $p = {chi_res['p_val']:.2e}$")
            st.write(f"- Cramér's $V = {chi_res['cramers_v']:.4f}$")
            st.success("Reject H₀: Payment method is associated with order status." if chi_res["p_val"] < 0.05 else "Fail to reject H₀.")
        else:
            st.info("Insufficient payment/status variety in current filter slice.")

    st.divider()
    st.markdown("### Key Business Insights (Observation → Interpretation → Business Impact)")
    render_insight_card(
        "1. Delivery Punctuality Drives Customer Satisfaction",
        "Delayed orders average 2.57 stars versus 4.29 stars for on-time orders (t = -89.38, p < 0.0001), with delay rates exceeding 13% in RJ, BA, CE, and MA.",
        "Late deliveries are the single strongest driver of 1-star reviews (r = -0.33 between delivery days and review score).",
        "Enforcing carrier SLAs and adjusting estimated delivery promises in high-delay states directly protects ratings and repeat purchase rates.",
    )
    render_insight_card(
        "2. Low Repeat Purchase Rate Represents a High-ROI Retention Opportunity",
        f"Only 3.12% of customers placed repeat orders, yet their average lifetime spend is {format_currency(307.66, currency, brl_to_inr_rate)} vs. {format_currency(160.28, currency, brl_to_inr_rate)} for one-time buyers.",
        "Post-purchase retention and loyalty loops are under-monetized compared to first-order acquisition.",
        "Targeted post-delivery loyalty offers for satisfied 4–5 star buyers can nearly double customer lifetime value.",
    )
    render_insight_card(
        "3. Category Basket Mix & Voucher Cancellation Risk",
        f"AOV varies significantly by category (F = 173.29, p < 0.0001; watches_gifts {format_currency(232.17, currency, brl_to_inr_rate)} vs. electronics {format_currency(81.34, currency, brl_to_inr_rate)}), while voucher transactions show a 1.99% cancellation rate vs. 0.46–0.58% for cards/boleto.",
        "High-AOV categories benefit from installment financing, whereas voucher workflows carry elevated cancellation friction.",
        "Pairing installment promotions on high-ticket categories with checkout validation improvements on voucher orders improves net conversion.",
    )
