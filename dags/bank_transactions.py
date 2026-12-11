from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.python import PythonOperator

import sys

sys.path.insert(0, "/opt/airflow")

from etl import run_etl


default_args = {
    "owner": "airflow",
    "retries": 1,
    "retry_delay": timedelta(minutes=5)
}


with DAG(
    dag_id="bank_transactions_etl",
    default_args=default_args,
    description="Bank transactions ETL pipeline",
    start_date=datetime(2026, 12, 11),
    schedule="@daily",
    catchup=False,
    tags=["bank", "etl"]
) as dag:

    run_bank_etl = PythonOperator(
        task_id="run_bank_etl",
        python_callable=run_etl
    )
    run_bank_etl
