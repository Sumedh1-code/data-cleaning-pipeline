"""
load.py
-------
Loads the cleaned DataFrame into a database (Postgres if DATABASE_URL
is set, otherwise a local SQLite file so the pipeline works with zero
setup) and also writes a CSV copy for quick inspection / portfolio
screenshots.
"""

import logging
import os
import pandas as pd
from sqlalchemy import create_engine

logger = logging.getLogger("pipeline.load")


def get_engine():
    """
    Return a SQLAlchemy engine.
    - If DATABASE_URL env var is set (e.g. a Postgres connection string
      from Supabase/Neon/Render), use that.
    - Otherwise fall back to a local SQLite file: data/pipeline.db
      This means the pipeline is fully runnable with NO external setup.
    """
    db_url = os.environ.get("DATABASE_URL")
    if db_url:
        logger.info("Using PostgreSQL connection from DATABASE_URL")
        return create_engine(db_url)
    else:
        logger.info("No DATABASE_URL set -- using local SQLite (data/pipeline.db)")
        os.makedirs("data", exist_ok=True)
        return create_engine("sqlite:///data/pipeline.db")


def load_to_database(df: pd.DataFrame, table_name: str) -> int:
    """Write DataFrame to the configured database, replacing the table."""
    engine = get_engine()
    df.to_sql(table_name, engine, if_exists="replace", index=False)
    logger.info(f"Loaded {len(df)} rows into table '{table_name}'")
    return len(df)


def load_to_csv(df: pd.DataFrame, path: str) -> str:
    """Write DataFrame to a CSV file as a portable, human-readable output."""
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    df.to_csv(path, index=False)
    logger.info(f"Wrote cleaned CSV to '{path}'")
    return path
