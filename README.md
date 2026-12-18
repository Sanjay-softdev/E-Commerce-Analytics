# Cart2Insights: Decoding E-Commerce Performance

An end-to-end e-commerce analytics solution built with **Python, Pandas, MySQL, SQLAlchemy, SciPy/Statsmodels, Matplotlib/Seaborn, Plotly, and Streamlit**. The project ingests 9 relational e-commerce tables, cleans and loads them into a normalized **MySQL** database with primary and foreign key constraints, engineers business features, performs exploratory data analysis and hypothesis testing, and delivers an interactive 6-section **Streamlit** dashboard.

---

## Project Objective & Business Use Cases
- Monitor overall marketplace KPIs (revenue, orders, customers, sellers, AOV, review scores).
- Analyze customer behavior, spending distribution, and repeat-purchase retention.
- Evaluate product category and seller performance alongside seller review ratings.
- Measure delivery times, delay rates by state, and the impact of late delivery on customer ratings.
- Validate business hypotheses statistically (T-Test, One-Way ANOVA, Chi-Square) and translate findings into actionable recommendations (`Observation → Interpretation → Business Impact`).

---

## Directory Structure

```text
E-Commerce Analytics/
├── data/
│   ├── raw/                         # 9 original CSV tables (excluded from Git)
│   └── cleaned/                     # 9 cleaned CSV tables (excluded from Git)
├── notebooks/
│   ├── 01_data_understanding.ipynb  # Business context, ER diagram, data dictionary
│   ├── 02_data_quality_analysis.ipynb # Missingness, duplicates, types, anomalies, outliers
│   ├── 03_data_cleaning.ipynb       # Standardization, deduplication, imputation, export
│   ├── 04_sql_analysis.ipynb        # MySQL DDL (PK/FK), ingestion, SQL business queries
│   ├── 05_feature_engineering.ipynb # Order, customer, and seller features persisted to MySQL
│   ├── 06_eda.ipynb                 # Univariate, bivariate, multivariate, trend & correlation EDA
│   └── 07_statistical_analysis.ipynb # T-Test, One-Way ANOVA, Chi-Square hypothesis tests
├── streamlit/
│   ├── app.py                       # 6-section interactive Streamlit dashboard
│   ├── database.py                  # Environment-driven MySQL + SQLAlchemy connection
│   ├── queries.py                   # Parameterized SQL queries (CTEs, joins, window functions)
│   └── utils.py                     # Formatting, live hypothesis tests & insight cards
├── .env.example                     # Template for MySQL connection credentials
├── .gitignore                       # Excludes .env, .venv/, and large CSV datasets
├── requirements.txt                 # Pinned Python dependencies
└── README.md
```

---

## Methodology & Workflow

1. **Data Understanding (`01_data_understanding.ipynb`):** Mapped all 9 tables (`customers`, `geolocation`, `orders`, `order_items`, `order_payments`, `order_reviews`, `products`, `sellers`, `product_category_name_translation`), composite keys (`order_items`, `order_payments`, `order_reviews`), and foreign-key relationships.
2. **Data Quality Audit (`02_data_quality_analysis.ipynb`):** Identified 261,831 exact duplicates in `geolocation`, string-typed timestamps, `int64` zip prefixes, column-name typos (`product_name_lenght`, `product_description_lenght`), 13 products with untranslated categories, 9 invalid payment rows (`not_defined` / zero-value), 4 zero-weight products, and right-skewed outliers.
3. **Data Cleaning (`03_data_cleaning.ipynb`):** Deduplicated `geolocation` to 19,015 canonical zip-code records, zero-padded zip prefixes, normalized city/state names, renamed product columns, expanded `category_translation` from 71 to 74 rows for full FK parity, imputed product dimensions by category median, and dropped 9 invalid payment records.
4. **MySQL Ingestion & SQL Analysis (`04_sql_analysis.ipynb`):** Created all 9 InnoDB tables in MySQL (`cart2insights`) with Primary Key and Foreign Key constraints, loaded cleaned CSVs via SQLAlchemy + PyMySQL, verified 100% row-count parity, and executed SQL queries using `JOIN`s, `GROUP BY`, `HAVING`, subqueries, CTEs, and window functions (`RANK`, `DENSE_RANK`, `LAG`, `SUM OVER`).
5. **Feature Engineering (`05_feature_engineering.ipynb`):** Engineered `total_order_value`, `delivery_days`, `delivery_delay_days`, `delivery_status`, `customer_order_count`, `customer_total_spending`, `customer_avg_order_value`, `is_repeat_customer`, `seller_revenue`, and `seller_order_count`, persisting `fact_orders_enriched`, `dim_customer_features`, and `dim_seller_features` into MySQL.
6. **Exploratory Data Analysis (`06_eda.ipynb`):** Visualized distributions, monthly revenue/order trends, category & state performance, delivery-delay impact, correlation matrix, and seller volume vs. rating.
7. **Statistical Analysis (`07_statistical_analysis.ipynb`):** Executed Welch's Two-Sample T-Test, One-Way ANOVA (with Alexander-Govern & Kruskal-Wallis checks), and Chi-Square Test of Independence at $\alpha = 0.05$.
8. **Interactive Dashboard (`streamlit/`):** Connected directly to MySQL with sidebar filters across 6 tabs: Business Overview, Sales Analysis, Customer Analysis, Seller & Product Analysis, Delivery Analysis, and Customer Experience & Insights.

---

## Key Verified Findings & Business Insights

| Metric / Test | Result | Business Insight |
|---|---|---|
| **Marketplace Scale** | **R\$ 16,008,872.12** payment revenue; **99,441** orders; **96,096** unique customers; **3,095** sellers; **R\$ 160.58** AOV; **4.086 / 5** avg review score | Revenue peaked in **2017-11** (**R\$ 1,172,191.68**, +53.28% MoM), led by `health_beauty`, `watches_gifts`, and `bed_bath_table`. |
| **Customer Retention** | **3.12%** repeat buyers (**2,997**) vs. **96.88%** one-time buyers; repeat avg LTV **R\$ 307.66** vs. **R\$ 160.28** | Repeat buyers spend nearly **2x** as much; targeted loyalty campaigns for 4–5 star first-time buyers represent major upside. |
| **Delivery vs. Satisfaction (T-Test)** | On-time mean **4.294** ($n=88,168$) vs. Delayed mean **2.567** ($n=7,662$); Welch $t = -89.38$, $p < 0.0001$, Cohen's $d = -1.45$ | Delayed orders suffer a **1.73-star drop**; `delivery_days` correlates negatively with review score ($r = -0.33$). High-delay states (`MA` 19.67%, `CE` 15.32%, `BA` 14.04%, `RJ` 13.47%) need tighter carrier SLAs. |
| **Category vs. AOV (One-Way ANOVA)** | 63 categories ($n=98,031$): $F = 173.29$, $p < 0.0001$, $\eta^2 = 0.0988$ | Top-15 AOV spans **R\$ 232.17** (`watches_gifts`) down to **R\$ 81.34** (`electronics`), supporting category-tailored installment & shipping thresholds. |
| **Payment vs. Order Status (Chi-Square)** | $\chi^2 = 190.88$, $\text{dof} = 6$, $p = 1.66 \times 10^{-38}$, Cramér's $V = 0.0303$ | `voucher` payments show a **1.99%** cancellation rate—roughly **3.4x–4.3x higher** than `credit_card` (0.58%), `boleto` (0.48%), and `debit_card` (0.46%). |

---

## Setup & Execution

### 1. Prerequisites
- Python 3.10+ (tested on Python 3.15)
- Running **MySQL** server (tested on MySQL 26.10.0)
- Raw dataset CSVs placed inside `data/raw/`

### 2. Environment Setup
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env
# Edit .env with your local MySQL host, port, user, password, and database (cart2insights)
```

### 3. Run Notebooks in Order
Execute notebooks `01` through `07` sequentially in `notebooks/` using the `.venv` kernel.

### 4. Launch the Streamlit Dashboard
```bash
.venv/bin/streamlit run streamlit/app.py
```
