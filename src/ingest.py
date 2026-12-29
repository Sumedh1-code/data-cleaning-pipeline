"""
ingest.py
---------
Reads raw data from CSV or Excel files into a pandas DataFrame,
and captures "before" stats so we can prove impact later
(row counts, column counts, null counts) — this is what backs up
resume metrics like "cut data quality issues by ~40%".
"""

import logging
import os
import pandas as pd

logger = logging.getLogger("pipeline.ingest")


def load_raw_data(file_path: str) -> pd.DataFrame:
    """Load a CSV or Excel file into a DataFrame."""
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Input file not found: {file_path}")

    ext = os.path.splitext(file_path)[1].lower()

    if ext == ".csv":
        df = pd.read_csv(file_path)
    elif ext in (".xlsx", ".xls"):
        df = pd.read_excel(file_path)
    else:
        raise ValueError(f"Unsupported file type: {ext}")

    logger.info(f"Loaded raw file '{file_path}' -> {df.shape[0]} rows, {df.shape[1]} columns")
    return df


def profile_dataframe(df: pd.DataFrame) -> dict:
    """Capture a quick 'before' snapshot of data quality issues."""
    profile = {
        "row_count": len(df),
        "column_count": df.shape[1],
        "null_counts": df.isnull().sum().to_dict(),
        "total_nulls": int(df.isnull().sum().sum()),
        "duplicate_rows": int(df.duplicated().sum()),
    }
    logger.info(
        f"Profile: {profile['row_count']} rows | "
        f"{profile['total_nulls']} total nulls | "
        f"{profile['duplicate_rows']} exact duplicate rows"
    )
    return profile
