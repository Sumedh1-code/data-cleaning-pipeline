"""
validate.py
-----------
Schema and sanity-check validation. Runs BEFORE cleaning so we know
exactly what's wrong with the raw data, and AFTER cleaning to confirm
the fixes worked. Nothing here silently deletes data -- it only flags
and logs, which is what makes a pipeline trustworthy for a business.
"""

import logging
import pandas as pd

logger = logging.getLogger("pipeline.validate")


def check_required_columns(df: pd.DataFrame, required_columns: list) -> list:
    """Return list of missing required columns (empty list = all present)."""
    missing = [col for col in required_columns if col not in df.columns]
    if missing:
        logger.error(f"Missing required columns: {missing}")
    else:
        logger.info("All required columns present.")
    return missing


def check_range_violations(df: pd.DataFrame, validation_rules: dict) -> dict:
    """
    Flag rows where numeric values fall outside expected ranges.
    Returns a dict of {column: violation_count}.
    """
    violations = {}
    for col, rules in (validation_rules or {}).items():
        if col not in df.columns:
            continue
        series = pd.to_numeric(df[col], errors="coerce")
        mask = pd.Series(False, index=df.index)
        if "min" in rules:
            mask |= series < rules["min"]
        if "max" in rules:
            mask |= series > rules["max"]
        count = int(mask.sum())
        if count:
            logger.warning(f"Column '{col}' has {count} rows outside expected range {rules}")
        violations[col] = count
    return violations


def check_dtype_failures(df: pd.DataFrame, dtypes: dict) -> dict:
    """
    Report how many values in each column can't be coerced to the
    expected dtype. Doesn't modify the data -- just reports.
    """
    failures = {}
    for col, dtype in (dtypes or {}).items():
        if col not in df.columns:
            continue
        if dtype in ("int", "float"):
            coerced = pd.to_numeric(df[col], errors="coerce")
        elif dtype == "datetime":
            coerced = pd.to_datetime(df[col], errors="coerce")
        else:
            failures[col] = 0
            continue
        fail_count = int(coerced.isna().sum() - df[col].isna().sum())
        fail_count = max(fail_count, 0)
        if fail_count:
            logger.warning(f"Column '{col}': {fail_count} values fail to coerce to {dtype}")
        failures[col] = fail_count
    return failures
