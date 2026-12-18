"""SQL queries powering all sections of the Cart2Insights Streamlit dashboard."""

FILTER_OPTIONS_SQL = """
SELECT
    MIN(DATE(order_purchase_timestamp)) AS min_date,
    MAX(DATE(order_purchase_timestamp)) AS max_date
FROM orders;
"""

STATES_LIST_SQL = """
SELECT DISTINCT customer_state
FROM customers
ORDER BY customer_state;
"""

CATEGORIES_LIST_SQL = """
SELECT DISTINCT product_category_name_english AS category
FROM category_translation
ORDER BY product_category_name_english;
"""


def build_where_clause(
    start_date: str,
    end_date: str,
    states: tuple[str, ...],
    categories: tuple[str, ...],
    include_canceled: bool = False,
    alias: str = "f",
) -> tuple[str, dict]:
    """Build parameterized SQL WHERE filters for fact_orders_enriched queries."""
    clauses = [
        f"{alias}.order_purchase_timestamp >= :start_dt",
        f"{alias}.order_purchase_timestamp < DATE_ADD(:end_dt, INTERVAL 1 DAY)",
    ]
    params: dict = {"start_dt": start_date, "end_dt": end_date}

    if not include_canceled:
        clauses.append(f"{alias}.order_status <> 'canceled'")

    if states:
        state_placeholders = ", ".join(f":st_{i}" for i in range(len(states)))
        clauses.append(f"{alias}.customer_state IN ({state_placeholders})")
        for i, st_val in enumerate(states):
            params[f"st_{i}"] = st_val

    if categories:
        cat_placeholders = ", ".join(f":cat_{i}" for i in range(len(categories)))
        clauses.append(f"{alias}.primary_category IN ({cat_placeholders})")
        for i, cat_val in enumerate(categories):
            params[f"cat_{i}"] = cat_val

    return " AND ".join(clauses), params


def overview_kpis_query(where_sql: str) -> str:
    """Return SQL for Business Overview KPIs using subqueries and aggregations."""
    return f"""
    SELECT
        ROUND(COALESCE(SUM(f.total_order_value), 0), 2) AS total_revenue,
        COUNT(DISTINCT f.order_id) AS total_orders,
        COUNT(DISTINCT f.customer_unique_id) AS total_customers,
        (
            SELECT COUNT(DISTINCT oi.seller_id)
            FROM order_items oi
            JOIN fact_orders_enriched f2 ON oi.order_id = f2.order_id
            WHERE {where_sql.replace('f.', 'f2.')}
        ) AS total_sellers,
        ROUND(COALESCE(AVG(f.total_order_value), 0), 2) AS avg_order_value,
        ROUND(COALESCE(AVG(f.review_score), 0), 2) AS avg_review_score
    FROM fact_orders_enriched f
    WHERE {where_sql};
    """


def payment_mix_query(where_sql: str) -> str:
    """Return SQL for payment method breakdown across filtered orders."""
    return f"""
    SELECT
        op.payment_type,
        COUNT(*) AS transactions,
        ROUND(SUM(op.payment_value), 2) AS total_payment_value,
        ROUND(AVG(op.payment_installments), 2) AS avg_installments
    FROM order_payments op
    JOIN fact_orders_enriched f ON op.order_id = f.order_id
    WHERE {where_sql}
    GROUP BY op.payment_type
    ORDER BY total_payment_value DESC;
    """


def monthly_revenue_trend_query(where_sql: str) -> str:
    """Return SQL with CTE and window functions for monthly revenue and MoM growth."""
    return f"""
    WITH monthly_sales AS (
        SELECT
            DATE_FORMAT(f.order_purchase_timestamp, '%Y-%m') AS order_month,
            COUNT(DISTINCT f.order_id) AS orders,
            ROUND(SUM(f.total_order_value), 2) AS revenue,
            ROUND(AVG(f.total_order_value), 2) AS avg_order_value
        FROM fact_orders_enriched f
        WHERE {where_sql}
        GROUP BY DATE_FORMAT(f.order_purchase_timestamp, '%Y-%m')
    )
    SELECT
        order_month,
        orders,
        revenue,
        avg_order_value,
        ROUND(
            100.0 * (revenue - LAG(revenue) OVER (ORDER BY order_month))
            / NULLIF(LAG(revenue) OVER (ORDER BY order_month), 0),
            2
        ) AS mom_growth_pct
    FROM monthly_sales
    ORDER BY order_month;
    """


def revenue_by_category_query(where_sql: str, limit: int = 15) -> str:
    """Return SQL for revenue and order count by category using window ranking."""
    return f"""
    SELECT
        f.primary_category AS category,
        COUNT(DISTINCT f.order_id) AS orders,
        ROUND(SUM(f.total_order_value), 2) AS revenue,
        ROUND(AVG(f.total_order_value), 2) AS avg_order_value,
        DENSE_RANK() OVER (ORDER BY SUM(f.total_order_value) DESC) AS revenue_rank
    FROM fact_orders_enriched f
    WHERE {where_sql}
      AND f.primary_category IS NOT NULL
    GROUP BY f.primary_category
    ORDER BY revenue DESC
    LIMIT {int(limit)};
    """


def top_products_query(where_sql: str, limit: int = 15) -> str:
    """Return SQL for top-selling products by revenue and units sold."""
    return f"""
    SELECT
        oi.product_id,
        ct.product_category_name_english AS category,
        COUNT(*) AS units_sold,
        COUNT(DISTINCT oi.order_id) AS order_count,
        ROUND(SUM(oi.price), 2) AS product_revenue,
        ROUND(AVG(oi.price), 2) AS avg_unit_price
    FROM order_items oi
    JOIN fact_orders_enriched f ON oi.order_id = f.order_id
    JOIN products p ON oi.product_id = p.product_id
    JOIN category_translation ct ON p.product_category_name = ct.product_category_name
    WHERE {where_sql}
    GROUP BY oi.product_id, ct.product_category_name_english
    ORDER BY product_revenue DESC
    LIMIT {int(limit)};
    """


def sales_by_location_query(where_sql: str) -> str:
    """Return SQL for sales, orders, and AOV by customer state."""
    return f"""
    SELECT
        f.customer_state,
        COUNT(DISTINCT f.order_id) AS orders,
        COUNT(DISTINCT f.customer_unique_id) AS unique_customers,
        ROUND(SUM(f.total_order_value), 2) AS revenue,
        ROUND(AVG(f.total_order_value), 2) AS avg_order_value
    FROM fact_orders_enriched f
    WHERE {where_sql}
    GROUP BY f.customer_state
    ORDER BY revenue DESC;
    """


def customer_repeat_summary_query(where_sql: str) -> str:
    """Return SQL comparing repeat vs. one-time customers using a CTE."""
    return f"""
    WITH filtered_cust AS (
        SELECT
            f.customer_unique_id,
            MAX(f.is_repeat_customer) AS is_repeat_customer,
            COUNT(DISTINCT f.order_id) AS orders_in_window,
            SUM(f.total_order_value) AS spending_in_window
        FROM fact_orders_enriched f
        WHERE {where_sql}
        GROUP BY f.customer_unique_id
    )
    SELECT
        CASE WHEN is_repeat_customer = 1 THEN 'Repeat Customer' ELSE 'New / One-Time Customer' END AS customer_type,
        COUNT(*) AS customer_count,
        ROUND(SUM(spending_in_window), 2) AS total_revenue,
        ROUND(AVG(spending_in_window), 2) AS avg_customer_spending
    FROM filtered_cust
    GROUP BY CASE WHEN is_repeat_customer = 1 THEN 'Repeat Customer' ELSE 'New / One-Time Customer' END;
    """


def top_customers_query(where_sql: str, limit: int = 15) -> str:
    """Return SQL for top customers by spending with HAVING filter."""
    return f"""
    SELECT
        f.customer_unique_id,
        f.customer_city,
        f.customer_state,
        COUNT(DISTINCT f.order_id) AS order_count,
        ROUND(SUM(f.total_order_value), 2) AS total_spending,
        ROUND(AVG(f.total_order_value), 2) AS avg_order_value,
        ROUND(AVG(f.review_score), 2) AS avg_review_score
    FROM fact_orders_enriched f
    WHERE {where_sql}
    GROUP BY f.customer_unique_id, f.customer_city, f.customer_state
    HAVING SUM(f.total_order_value) > 0
    ORDER BY total_spending DESC
    LIMIT {int(limit)};
    """


def customer_spending_distribution_query(where_sql: str) -> str:
    """Return customer spending totals for distribution plotting."""
    return f"""
    SELECT
        f.customer_unique_id,
        f.customer_state,
        ROUND(SUM(f.total_order_value), 2) AS customer_spending
    FROM fact_orders_enriched f
    WHERE {where_sql}
    GROUP BY f.customer_unique_id, f.customer_state
    HAVING SUM(f.total_order_value) > 0;
    """


def top_sellers_query(
    where_sql: str,
    min_orders: int = 10,
    sort_by: str = "Revenue",
    limit: int = 20,
) -> str:
    """Return SQL for sellers filtered by minimum orders and sorted by the chosen metric."""
    sort_map = {
        "Revenue": "seller_revenue DESC",
        "Order Volume": "seller_order_count DESC, seller_revenue DESC",
        "Avg Rating (Highest)": "avg_seller_rating DESC, seller_order_count DESC",
        "Avg Rating (Lowest)": "avg_seller_rating ASC, seller_order_count DESC",
    }
    order_clause = sort_map.get(sort_by, "seller_revenue DESC")
    return f"""
    WITH seller_metrics AS (
        SELECT
            s.seller_id,
            s.seller_city,
            s.seller_state,
            COUNT(DISTINCT oi.order_id) AS seller_order_count,
            COUNT(*) AS items_sold,
            ROUND(SUM(oi.price + oi.freight_value), 2) AS seller_revenue,
            ROUND(AVG(f.review_score), 2) AS avg_seller_rating
        FROM order_items oi
        JOIN fact_orders_enriched f ON oi.order_id = f.order_id
        JOIN sellers s ON oi.seller_id = s.seller_id
        WHERE {where_sql}
        GROUP BY s.seller_id, s.seller_city, s.seller_state
        HAVING COUNT(DISTINCT oi.order_id) >= :min_orders
    )
    SELECT
        *,
        COUNT(*) OVER () AS qualifying_sellers,
        RANK() OVER (ORDER BY seller_revenue DESC) AS revenue_rank
    FROM seller_metrics
    ORDER BY {order_clause}
    LIMIT {int(limit)};
    """


def category_performance_query(where_sql: str) -> str:
    """Return SQL for product/category revenue, orders, AOV, and review rating."""
    return f"""
    SELECT
        f.primary_category AS category,
        COUNT(DISTINCT f.order_id) AS orders,
        ROUND(SUM(f.total_order_value), 2) AS revenue,
        ROUND(AVG(f.total_order_value), 2) AS avg_order_value,
        ROUND(AVG(f.review_score), 2) AS avg_review_score
    FROM fact_orders_enriched f
    WHERE {where_sql}
      AND f.primary_category IS NOT NULL
    GROUP BY f.primary_category
    HAVING COUNT(DISTINCT f.order_id) >= 10
    ORDER BY revenue DESC;
    """


def delivery_overview_query(where_sql: str) -> str:
    """Return SQL for delivery KPIs (avg delivery days, on-time vs delayed counts)."""
    return f"""
    SELECT
        COUNT(*) AS delivered_orders,
        ROUND(AVG(f.delivery_days), 2) AS avg_delivery_days,
        SUM(CASE WHEN f.is_delayed = 0 THEN 1 ELSE 0 END) AS on_time_orders,
        SUM(CASE WHEN f.is_delayed = 1 THEN 1 ELSE 0 END) AS delayed_orders,
        ROUND(100.0 * SUM(CASE WHEN f.is_delayed = 1 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS delay_rate_pct
    FROM fact_orders_enriched f
    WHERE {where_sql}
      AND f.delivery_status IN ('On Time', 'Delayed');
    """


def delivery_by_location_query(where_sql: str) -> str:
    """Return SQL for delivery time and delay rate by customer state."""
    return f"""
    SELECT
        f.customer_state,
        COUNT(*) AS delivered_orders,
        ROUND(AVG(f.delivery_days), 2) AS avg_delivery_days,
        ROUND(AVG(f.delivery_delay_days), 2) AS avg_delay_days,
        SUM(CASE WHEN f.is_delayed = 1 THEN 1 ELSE 0 END) AS delayed_orders,
        ROUND(100.0 * SUM(CASE WHEN f.is_delayed = 1 THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS delay_rate_pct
    FROM fact_orders_enriched f
    WHERE {where_sql}
      AND f.delivery_status IN ('On Time', 'Delayed')
    GROUP BY f.customer_state
    ORDER BY delivered_orders DESC;
    """


def delivery_vs_review_query(where_sql: str) -> str:
    """Return SQL comparing delivery status/delay buckets vs. customer review scores."""
    return f"""
    SELECT
        f.delivery_status,
        COUNT(*) AS reviewed_orders,
        ROUND(AVG(f.review_score), 3) AS avg_review_score,
        ROUND(AVG(f.delivery_days), 2) AS avg_delivery_days
    FROM fact_orders_enriched f
    WHERE {where_sql}
      AND f.delivery_status IN ('On Time', 'Delayed')
      AND f.review_score IS NOT NULL
    GROUP BY f.delivery_status;
    """


def review_distribution_query(where_sql: str) -> str:
    """Return SQL for review score frequency distribution."""
    return f"""
    SELECT
        ROUND(f.review_score) AS review_score,
        COUNT(*) AS order_count
    FROM fact_orders_enriched f
    WHERE {where_sql}
      AND f.review_score IS NOT NULL
    GROUP BY ROUND(f.review_score)
    ORDER BY review_score;
    """


def reviews_by_category_query(where_sql: str) -> str:
    """Return SQL for average review score by category (with >= 30 reviewed orders)."""
    return f"""
    SELECT
        f.primary_category AS category,
        COUNT(*) AS reviewed_orders,
        ROUND(AVG(f.review_score), 2) AS avg_review_score,
        ROUND(100.0 * SUM(CASE WHEN f.review_score >= 4 THEN 1 ELSE 0 END) / COUNT(*), 2) AS positive_pct,
        ROUND(100.0 * SUM(CASE WHEN f.review_score = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS one_star_pct
    FROM fact_orders_enriched f
    WHERE {where_sql}
      AND f.primary_category IS NOT NULL
      AND f.review_score IS NOT NULL
    GROUP BY f.primary_category
    HAVING COUNT(*) >= 30
    ORDER BY avg_review_score DESC;
    """


def rating_vs_delivery_buckets_query(where_sql: str) -> str:
    """Return SQL grouping orders by delivery time buckets to show satisfaction decay."""
    return f"""
    SELECT
        CASE
            WHEN f.delivery_days <= 5 THEN '01. 0–5 days'
            WHEN f.delivery_days <= 10 THEN '02. 6–10 days'
            WHEN f.delivery_days <= 15 THEN '03. 11–15 days'
            WHEN f.delivery_days <= 25 THEN '04. 16–25 days'
            ELSE '05. >25 days'
        END AS delivery_bucket,
        COUNT(*) AS order_count,
        ROUND(AVG(f.review_score), 2) AS avg_review_score,
        ROUND(100.0 * SUM(CASE WHEN f.is_delayed = 1 THEN 1 ELSE 0 END) / COUNT(*), 2) AS delay_rate_pct
    FROM fact_orders_enriched f
    WHERE {where_sql}
      AND f.delivery_days IS NOT NULL
      AND f.review_score IS NOT NULL
    GROUP BY delivery_bucket
    ORDER BY delivery_bucket;
    """


def statistical_samples_query(where_sql: str) -> str:
    """Return SQL for live statistical hypothesis testing on the filtered slice."""
    return f"""
    SELECT
        f.order_id,
        f.delivery_status,
        f.review_score,
        f.primary_category,
        f.total_order_value
    FROM fact_orders_enriched f
    WHERE {where_sql};
    """


def payment_status_sample_query(where_sql: str) -> str:
    """Return SQL for Chi-Square payment method vs. order status hypothesis test."""
    return f"""
    SELECT
        op.payment_type,
        f.order_status
    FROM order_payments op
    JOIN fact_orders_enriched f ON op.order_id = f.order_id
    WHERE {where_sql};
    """
