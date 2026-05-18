from __future__ import annotations

import os
from math import asin, sqrt
from pathlib import Path

import numpy as np
import pandas as pd
import psycopg2
from dotenv import load_dotenv
from scipy.stats import norm


PROJECT_ROOT = Path(__file__).resolve().parents[1]
load_dotenv(PROJECT_ROOT / ".env")


def get_connection():
    return psycopg2.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        user=os.getenv("POSTGRES_USER", "postgres"),
        password=os.getenv("POSTGRES_PASSWORD", ""),
        dbname=os.getenv("POSTGRES_DB", "ecommerce_db"),
    )


def run_query(query: str, params: tuple | None = None) -> tuple[pd.DataFrame, str | None]:
    try:
        with get_connection() as connection:
            dataframe = pd.read_sql_query(query, connection, params=params)
        return dataframe, None
    except Exception as exc:  # pragma: no cover - dashboard fallback branch
        return pd.DataFrame(), str(exc)


def load_overview_metrics() -> tuple[dict[str, float | int], str | None]:
    query = """
        select
            coalesce(sum(order_value), 0) as total_revenue,
            count(*) as total_orders,
            coalesce(avg(order_value), 0) as average_order_value,
            coalesce(avg(delivery_days), 0) as average_delivery_days
        from analytics.fct_orders
        where order_status not in ('canceled', 'unavailable')
    """
    dataframe, error = run_query(query)
    if dataframe.empty:
        return {
            "total_revenue": 0,
            "total_orders": 0,
            "average_order_value": 0,
            "average_delivery_days": 0,
        }, error

    row = dataframe.iloc[0]
    return {
        "total_revenue": float(row["total_revenue"]),
        "total_orders": int(row["total_orders"]),
        "average_order_value": float(row["average_order_value"]),
        "average_delivery_days": float(row["average_delivery_days"]),
    }, error


def load_monthly_revenue() -> tuple[pd.DataFrame, str | None]:
    query = """
        select
            date_trunc('month', purchased_at)::date as order_month,
            sum(order_value) as revenue
        from analytics.fct_orders
        where order_status not in ('canceled', 'unavailable')
        group by 1
        order by 1
    """
    return run_query(query)


def load_order_status_mix() -> tuple[pd.DataFrame, str | None]:
    query = """
        select
            order_status,
            count(*) as order_count
        from analytics.fct_orders
        group by 1
        order by order_count desc
    """
    return run_query(query)


def load_state_options() -> tuple[list[dict[str, str]], str | None]:
    dataframe, error = run_query(
        """
        select distinct customer_state
        from analytics.dim_customers
        where customer_state is not null
        order by customer_state
        """
    )
    options = [{"label": "All states", "value": "ALL"}]
    options.extend(
        {"label": value, "value": value}
        for value in dataframe.get("customer_state", pd.Series(dtype=str)).tolist()
    )
    return options, error


def load_rfm_data(state: str | None = None) -> tuple[pd.DataFrame, str | None]:
    if state and state != "ALL":
        query = """
            select *
            from analytics.mrt_rfm
            where customer_state = %s
        """
        return run_query(query, (state,))

    query = "select * from analytics.mrt_rfm"
    return run_query(query)


def simulate_ab_test(seed: int = 42) -> tuple[dict[str, object], str | None]:
    customers, error = run_query(
        """
        select customer_unique_id
        from analytics.dim_customers
        where coalesce(order_count, 0) > 0
        order by customer_unique_id
        """
    )
    if customers.empty:
        return {
            "summary": pd.DataFrame(
                {
                    "group": ["control", "treatment"],
                    "customers": [0, 0],
                    "conversions": [0, 0],
                    "conversion_rate": [0.0, 0.0],
                    "ci_half_width": [0.0, 0.0],
                }
            ),
            "p_value": 1.0,
            "z_statistic": 0.0,
            "confidence_interval": (0.0, 0.0),
            "cohens_h": 0.0,
            "recommendation": "Load the warehouse first to generate simulated A/B test results.",
            "assumption": "Control conversion is assumed at 10% and treatment at 13% for the simulation.",
        }, error

    rng = np.random.default_rng(seed)
    experiment = customers.copy()
    experiment["group"] = np.where(rng.random(len(experiment)) < 0.5, "control", "treatment")

    control_rate = 0.10
    treatment_rate = 0.13
    experiment["conversion_probability"] = np.where(
        experiment["group"] == "treatment",
        treatment_rate,
        control_rate,
    )
    experiment["converted"] = rng.binomial(1, experiment["conversion_probability"])

    summary = (
        experiment.groupby("group", as_index=False)
        .agg(
            customers=("customer_unique_id", "count"),
            conversions=("converted", "sum"),
        )
        .sort_values("group")
        .reset_index(drop=True)
    )
    summary["conversion_rate"] = summary["conversions"] / summary["customers"]
    summary["standard_error"] = np.sqrt(
        summary["conversion_rate"] * (1 - summary["conversion_rate"]) / summary["customers"]
    )
    summary["ci_half_width"] = 1.96 * summary["standard_error"]

    control_row = summary.loc[summary["group"] == "control"].iloc[0]
    treatment_row = summary.loc[summary["group"] == "treatment"].iloc[0]

    pooled_rate = (
        (control_row["conversions"] + treatment_row["conversions"])
        / (control_row["customers"] + treatment_row["customers"])
    )
    pooled_se = sqrt(
        pooled_rate
        * (1 - pooled_rate)
        * ((1 / control_row["customers"]) + (1 / treatment_row["customers"]))
    )
    diff = treatment_row["conversion_rate"] - control_row["conversion_rate"]
    z_statistic = diff / pooled_se
    p_value = 2 * norm.sf(abs(z_statistic))

    unpooled_se = sqrt(
        (control_row["conversion_rate"] * (1 - control_row["conversion_rate"]) / control_row["customers"])
        + (treatment_row["conversion_rate"] * (1 - treatment_row["conversion_rate"]) / treatment_row["customers"])
    )
    confidence_interval = (
        diff - 1.96 * unpooled_se,
        diff + 1.96 * unpooled_se,
    )
    cohens_h = (
        2 * asin(sqrt(treatment_row["conversion_rate"]))
        - 2 * asin(sqrt(control_row["conversion_rate"]))
    )

    if p_value < 0.05 and diff > 0:
        recommendation = (
            "The simulated treatment lift is statistically significant. "
            "Rolling the new checkout to a broader audience is justified, with a follow-up guardrail on revenue per order."
        )
    else:
        recommendation = (
            "The simulated lift is not strong enough to recommend a rollout yet. "
            "Keep the test running longer or pair it with richer funnel instrumentation."
        )

    return {
        "summary": summary,
        "p_value": float(p_value),
        "z_statistic": float(z_statistic),
        "confidence_interval": confidence_interval,
        "cohens_h": float(cohens_h),
        "recommendation": recommendation,
        "assumption": "Control conversion is assumed at 10% and treatment at 13% for the simulation.",
    }, error

