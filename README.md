# E-Commerce Analytics Platform

This project builds a complete analytics stack on top of the Olist Brazilian E-Commerce dataset using Python, PostgreSQL, dbt, Apache Airflow, and Plotly Dash. The platform ingests raw Kaggle CSVs into PostgreSQL, transforms them into analytics-ready marts with dbt, orchestrates the daily pipeline in Airflow, and exposes KPI, segmentation, and A/B testing views through a multi-page dashboard.

## Architecture

```text
Kaggle Olist CSVs
        |
        v
ingest/load_raw.py
  - creates ecommerce_db
  - loads CSVs into raw.*
        |
        v
PostgreSQL
  raw schema
        |
        v
dbt (ecommerce_dbt)
  staging schema  -> cleaned source models
  analytics schema -> fct_orders, dim_customers, dim_products, mrt_rfm
        |
        +------------------------+
        |                        |
        v                        v
analysis/ab_test.ipynb     dashboard/app.py
  simulated checkout test    KPI + RFM + A/B pages
        |
        v
Airflow DAG
  daily load -> dbt run -> dbt test -> Slack notification
```

## Project Structure

```text
ecommerce-analytics/
├── analysis/
├── dashboard/
├── dags/
├── data/
│   └── raw/
├── ecommerce_dbt/
├── ingest/
├── requirements.txt
└── README.md
```

## Setup

1. Create a Python environment and install dependencies:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. Copy the environment template and fill in your PostgreSQL and Slack settings:

   ```bash
   cp .env.example .env
   ```

3. Download the Olist dataset from Kaggle and place all CSV files in [`data/raw/`](/Users/reha/Desktop/GitHub Projects/ecommerce-analytics/data/raw).

4. Run the raw load. The script creates `ecommerce_db` automatically if it does not already exist:

   ```bash
   python ingest/load_raw.py
   ```

5. Run dbt transformations and tests:

   ```bash
   set -a
   source .env
   set +a
   export DBT_PROFILES_DIR=$(pwd)/ecommerce_dbt
   dbt run --project-dir ecommerce_dbt --profiles-dir ecommerce_dbt
   dbt test --project-dir ecommerce_dbt --profiles-dir ecommerce_dbt
   ```

6. Launch the Dash app:

   ```bash
   python dashboard/app.py
   ```

7. Start Airflow and add the DAG from [`dags/ecommerce_pipeline.py`](/Users/reha/Desktop/GitHub Projects/ecommerce-analytics/dags/ecommerce_pipeline.py) to your Airflow deployment.

8. Open and run the notebook at [`analysis/ab_test.ipynb`](/Users/reha/Desktop/GitHub Projects/ecommerce-analytics/analysis/ab_test.ipynb) for the simulated checkout experiment analysis.

## dbt Models

- `staging`: cleans and renames the Olist raw tables into analytics-friendly column names.
- `fct_orders`: one row per order with status, order value, delivery timing, and review score.
- `dim_customers`: customer location plus order count and spend rolled up at `customer_unique_id`.
- `dim_products`: translated category, average review score, and a proxy return rate based on canceled or unavailable orders.
- `mrt_rfm`: RFM scoring and segment labeling using SQL window functions.

## Business Insights

1. Delivery performance is a leading indicator of customer satisfaction: once `fct_orders` is built, late deliveries can be tied directly to lower review scores and higher service risk.
2. Revenue is geographically concentrated: `dim_customers` makes it easy to confirm that a small set of high-density states contributes a disproportionate share of orders and spend.
3. Repeat value is unevenly distributed: `mrt_rfm` typically shows a compact high-value cohort alongside a broad base of low-frequency buyers, making win-back and loyalty programs high-leverage actions.

## Notes

- All database credentials live in `.env`; nothing is hardcoded in Python or dbt.
- The raw ingestion script loads every CSV in `data/raw` and mirrors each file name to a `raw.<table_name>` table.
- The product "return rate" is modeled as the share of product line items in orders with `canceled` or `unavailable` statuses because the public Olist dataset does not include a dedicated returns fact table.
