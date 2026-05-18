from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Iterable

import pandas as pd
import psycopg2
from dotenv import load_dotenv
from psycopg2 import sql
from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.engine import URL


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = PROJECT_ROOT / "data" / "raw"


def load_environment() -> None:
    load_dotenv(PROJECT_ROOT / ".env")


def get_connection_settings() -> dict[str, str]:
    return {
        "host": os.getenv("POSTGRES_HOST", "localhost"),
        "port": os.getenv("POSTGRES_PORT", "5432"),
        "user": os.getenv("POSTGRES_USER", "postgres"),
        "password": os.getenv("POSTGRES_PASSWORD", ""),
        "database": os.getenv("POSTGRES_DB", "ecommerce_db"),
        "admin_database": os.getenv("POSTGRES_ADMIN_DB", "postgres"),
    }


def ensure_database_exists(settings: dict[str, str]) -> None:
    admin_connection = psycopg2.connect(
        host=settings["host"],
        port=settings["port"],
        user=settings["user"],
        password=settings["password"],
        dbname=settings["admin_database"],
    )
    admin_connection.autocommit = True

    try:
        with admin_connection.cursor() as cursor:
            cursor.execute(
                "SELECT 1 FROM pg_database WHERE datname = %s",
                (settings["database"],),
            )
            database_exists = cursor.fetchone() is not None

            if not database_exists:
                cursor.execute(
                    sql.SQL("CREATE DATABASE {}").format(
                        sql.Identifier(settings["database"])
                    )
                )
                print(f"Created database '{settings['database']}'.")
            else:
                print(f"Database '{settings['database']}' already exists.")
    finally:
        admin_connection.close()


def build_engine(settings: dict[str, str]) -> Engine:
    connection_url = URL.create(
        "postgresql+psycopg2",
        username=settings["user"],
        password=settings["password"],
        host=settings["host"],
        port=int(settings["port"]),
        database=settings["database"],
    )
    return create_engine(connection_url, future=True)


def ensure_raw_schema(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(text("CREATE SCHEMA IF NOT EXISTS raw"))


def discover_csv_files(data_dir: Path) -> list[Path]:
    if not data_dir.exists():
        raise FileNotFoundError(
            f"Data directory '{data_dir}' does not exist. "
            "Download the Olist CSV files and place them there before loading."
        )

    csv_files = sorted(data_dir.glob("*.csv"))
    if not csv_files:
        raise FileNotFoundError(
            f"No CSV files were found in '{data_dir}'. "
            "Expected the Olist dataset files here."
        )
    return csv_files


def normalize_table_name(file_path: Path) -> str:
    return file_path.stem.strip().lower().replace(" ", "_")


def load_csv_to_raw(engine: Engine, csv_path: Path, chunksize: int = 25_000) -> None:
    table_name = normalize_table_name(csv_path)
    print(f"Loading '{csv_path.name}' into raw.{table_name} ...")

    dataframe_iterator: Iterable[pd.DataFrame] = pd.read_csv(
        csv_path,
        chunksize=chunksize,
        low_memory=False,
    )

    first_chunk = True
    total_rows = 0
    for chunk in dataframe_iterator:
        total_rows += len(chunk)
        chunk.to_sql(
            name=table_name,
            con=engine,
            schema="raw",
            if_exists="replace" if first_chunk else "append",
            index=False,
            method="multi",
            chunksize=5_000,
        )
        first_chunk = False

    print(f"Loaded {total_rows:,} rows into raw.{table_name}.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Create ecommerce_db and load the Olist CSV files into raw schema tables."
    )
    parser.add_argument(
        "--data-dir",
        default=os.getenv("DATA_DIR", str(DEFAULT_DATA_DIR)),
        help="Directory that contains the Olist CSV files.",
    )
    return parser.parse_args()


def main() -> None:
    load_environment()
    args = parse_args()
    settings = get_connection_settings()
    data_dir = Path(args.data_dir).expanduser()
    if not data_dir.is_absolute():
        data_dir = PROJECT_ROOT / data_dir
    data_dir = data_dir.resolve()

    ensure_database_exists(settings)
    engine = build_engine(settings)
    ensure_raw_schema(engine)

    for csv_file in discover_csv_files(data_dir):
        load_csv_to_raw(engine, csv_file)

    print("Raw ingestion completed successfully.")


if __name__ == "__main__":
    main()
