from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import requests
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator
from airflow.utils.trigger_rule import TriggerRule
from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DBT_PROJECT_DIR = PROJECT_ROOT / "ecommerce_dbt"
LOAD_SCRIPT = PROJECT_ROOT / "ingest" / "load_raw.py"

load_dotenv(PROJECT_ROOT / ".env")


def run_load_raw() -> None:
    subprocess.run(
        [sys.executable, str(LOAD_SCRIPT)],
        cwd=PROJECT_ROOT,
        check=True,
    )


def send_slack_notification(status: str, **context: dict) -> None:
    webhook_url = os.getenv("SLACK_WEBHOOK_URL")
    if not webhook_url:
        print("SLACK_WEBHOOK_URL is not configured; skipping Slack notification.")
        return

    task_instance = context.get("task_instance")
    execution_date = context.get("ds")
    dag_id = context["dag"].dag_id
    task_id = task_instance.task_id if task_instance else "unknown"

    payload = {
        "text": (
            f"*E-commerce pipeline {status}*\n"
            f"DAG: `{dag_id}`\n"
            f"Task: `{task_id}`\n"
            f"Execution date: `{execution_date}`"
        )
    }
    response = requests.post(webhook_url, json=payload, timeout=10)
    response.raise_for_status()


default_args = {
    "owner": "analytics",
    "depends_on_past": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
}


with DAG(
    dag_id="ecommerce_pipeline",
    description="Daily Olist ingestion, dbt transformation, and test pipeline.",
    start_date=datetime(2024, 1, 1),
    schedule_interval="@daily",
    catchup=False,
    default_args=default_args,
    tags=["ecommerce", "olist"],
) as dag:
    load_raw = PythonOperator(
        task_id="load_raw",
        python_callable=run_load_raw,
    )

    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=(
            f"cd {PROJECT_ROOT} "
            f"&& set -a && source .env && set +a "
            f"&& export DBT_PROFILES_DIR={DBT_PROJECT_DIR} "
            f"&& dbt run --project-dir {DBT_PROJECT_DIR} --profiles-dir {DBT_PROJECT_DIR}"
        ),
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=(
            f"cd {PROJECT_ROOT} "
            f"&& set -a && source .env && set +a "
            f"&& export DBT_PROFILES_DIR={DBT_PROJECT_DIR} "
            f"&& dbt test --project-dir {DBT_PROJECT_DIR} --profiles-dir {DBT_PROJECT_DIR}"
        ),
    )

    notify_success = PythonOperator(
        task_id="notify_success",
        python_callable=send_slack_notification,
        op_kwargs={"status": "succeeded"},
    )

    notify_failure = PythonOperator(
        task_id="notify_failure",
        python_callable=send_slack_notification,
        op_kwargs={"status": "failed"},
        trigger_rule=TriggerRule.ONE_FAILED,
    )

    load_raw >> dbt_run >> dbt_test >> notify_success
    [load_raw, dbt_run, dbt_test] >> notify_failure

