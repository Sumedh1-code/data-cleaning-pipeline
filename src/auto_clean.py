"""
auto_clean.py
-------------
Fully automatic cleaning: no config file needed. Given ANY raw
DataFrame, this module:
  1. Infers each column's type (numeric / datetime / categorical-text)
  2. Picks a sensible missing-value strategy per inferred type
  3. Coerces types, fills missing values, removes duplicate rows
  4. Returns the cleaned DataFrame + a detailed report of every
     decision it made and every fix it applied

This is what powers the "just upload a file and it cleans itself"
experience in app.py.
"""

import warnings
import pandas as pd
import numpy as np

warnings.filterwarnings("ignore", message="Could not infer format")


def _looks_like_datetime(series: pd.Series, sample_size: int = 50) -> bool:
    """Heuristic: try parsing a sample of non-null values as dates."""
    sample = series.dropna().astype(str).head(sample_size)
    if sample.empty:
        return False
    parsed = pd.to_datetime(sample, errors="coerce")
    success_rate = parsed.notna().mean()
    return success_rate > 0.8


def _looks_like_numeric(series: pd.Series, sample_size: int = 200) -> bool:
    """Heuristic: try coercing a sample of non-null values to numeric."""
    sample = series.dropna().head(sample_size)
    if sample.empty:
        return False
    parsed = pd.to_numeric(sample, errors="coerce")
    success_rate = parsed.notna().mean()
    return success_rate > 0.8


def infer_column_types(df: pd.DataFrame) -> dict:
    """
    Classify every column as one of: 'numeric', 'datetime', 'categorical'.
    Returns {column_name: inferred_type}
    """
    inferred = {}
    for col in df.columns:
        series = df[col]
        if pd.api.types.is_numeric_dtype(series):
            inferred[col] = "numeric"
        elif pd.api.types.is_datetime64_any_dtype(series):
            inferred[col] = "datetime"
        elif _looks_like_datetime(series):
            inferred[col] = "datetime"
        elif _looks_like_numeric(series):
            inferred[col] = "numeric"
        else:
            inferred[col] = "categorical"
    return inferred


def auto_clean(df: pd.DataFrame, dedup: bool = True) -> tuple[pd.DataFrame, dict]:
    """
    Automatically clean a DataFrame with no external config.

    Strategy per inferred type:
      - numeric:     coerce to numeric, fill missing with MEDIAN
      - datetime:    coerce to datetime, fill missing with FORWARD FILL,
                     then back-fill any still-missing at the very start
      - categorical: strip whitespace, fill missing with MODE (most
                     frequent value), or "Unknown" if no mode exists

    Returns (cleaned_df, report) where report is a dict describing
    every action taken, suitable for display in a UI.
    """
    report = {
        "rows_before": len(df),
        "columns": len(df.columns),
        "column_types_detected": {},
        "actions": [],
        "missing_values_filled": {},
        "duplicates_removed": 0,
        "rows_after": None,
    }

    df = df.copy()

    # Strip whitespace from column names themselves
    df.columns = [str(c).strip() for c in df.columns]

    inferred_types = infer_column_types(df)
    report["column_types_detected"] = inferred_types

    for col, kind in inferred_types.items():
        n_missing_before = df[col].isna().sum()

        if kind == "numeric":
            df[col] = pd.to_numeric(df[col], errors="coerce")
            if df[col].isna().any():
                fill_value = df[col].median()
                df[col] = df[col].fillna(fill_value)
                report["actions"].append(
                    f"'{col}': detected as numeric, filled missing values with median ({round(fill_value, 2)})"
                )

        elif kind == "datetime":
            df[col] = pd.to_datetime(df[col], errors="coerce")
            if df[col].isna().any():
                df[col] = df[col].ffill().bfill()
                report["actions"].append(
                    f"'{col}': detected as date/time, unparseable values forward/back-filled from neighboring rows"
                )

        else:  # categorical
            df[col] = df[col].astype(str).str.strip()
            df[col] = df[col].replace({"nan": np.nan, "None": np.nan, "": np.nan})
            if df[col].isna().any():
                mode_series = df[col].mode(dropna=True)
                fill_value = mode_series.iloc[0] if not mode_series.empty else "Unknown"
                df[col] = df[col].fillna(fill_value)
                report["actions"].append(
                    f"'{col}': detected as text/category, filled missing values with most common value ('{fill_value}')"
                )

        n_filled = n_missing_before - df[col].isna().sum()
        if n_filled > 0:
            report["missing_values_filled"][col] = int(n_filled)

    # Remove fully duplicate rows
    if dedup:
        before = len(df)
        df = df.drop_duplicates(keep="first").reset_index(drop=True)
        removed = before - len(df)
        report["duplicates_removed"] = int(removed)
        if removed:
            report["actions"].append(f"Removed {removed} fully duplicate rows")

    report["rows_after"] = len(df)
    return df, report
