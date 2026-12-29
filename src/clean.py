"""
clean.py
--------
The core cleaning engine. Every rule here is driven by the config
file (config/dataset_config.yaml), NOT hardcoded -- that's what makes
this a "configurable pipeline" rather than a one-off script, and lets
you point it at a completely different dataset just by editing YAML.
"""

import logging
import pandas as pd

logger = logging.getLogger("pipeline.clean")


def coerce_dtypes(df: pd.DataFrame, dtypes: dict) -> pd.DataFrame:
    """Coerce each column to its configured dtype, logging failures."""
    df = df.copy()
    for col, dtype in (dtypes or {}).items():
        if col not in df.columns:
            continue
        before_na = df[col].isna().sum()
        if dtype == "int":
            df[col] = pd.to_numeric(df[col], errors="coerce")
        elif dtype == "float":
            df[col] = pd.to_numeric(df[col], errors="coerce")
        elif dtype == "datetime":
            df[col] = pd.to_datetime(df[col], errors="coerce")
        elif dtype == "str":
            df[col] = df[col].astype(str).str.strip()
            df[col] = df[col].replace({"nan": None, "None": None, "": None})
        after_na = df[col].isna().sum()
        new_failures = after_na - before_na
        if new_failures > 0:
            logger.info(f"Coerced '{col}' to {dtype}: {new_failures} values became null (unparseable)")
    return df


def remove_duplicates(df: pd.DataFrame, dedup_keys: list) -> pd.DataFrame:
    """Drop duplicate rows based on configured key columns."""
    before = len(df)
    keys = [k for k in (dedup_keys or []) if k in df.columns]
    if keys:
        df = df.drop_duplicates(subset=keys, keep="first")
    else:
        df = df.drop_duplicates(keep="first")
    removed = before - len(df)
    logger.info(f"Removed {removed} duplicate rows (keys={keys or 'all columns'})")
    return df.reset_index(drop=True)


def handle_missing_values(df: pd.DataFrame, strategy: dict) -> pd.DataFrame:
    """
    Apply a per-column missing-value strategy from config.
    Supported: mean, median, mode, drop_row, ffill, bfill, fill_value:<x>
    """
    df = df.copy()
    rows_before = len(df)

    for col, rule in (strategy or {}).items():
        if col not in df.columns:
            continue
        n_missing = df[col].isna().sum()
        if n_missing == 0:
            continue

        if rule == "mean":
            df[col] = df[col].fillna(pd.to_numeric(df[col], errors="coerce").mean())
        elif rule == "median":
            df[col] = df[col].fillna(pd.to_numeric(df[col], errors="coerce").median())
        elif rule == "mode":
            mode_val = df[col].mode(dropna=True)
            if not mode_val.empty:
                df[col] = df[col].fillna(mode_val.iloc[0])
        elif rule == "ffill":
            df[col] = df[col].ffill()
        elif rule == "bfill":
            df[col] = df[col].bfill()
        elif rule == "drop_row":
            df = df[df[col].notna()]
        elif isinstance(rule, str) and rule.startswith("fill_value:"):
            value = rule.split(":", 1)[1]
            df[col] = df[col].fillna(value)
        else:
            logger.warning(f"Unknown missing-value strategy '{rule}' for column '{col}', skipping")
            continue

        logger.info(f"Column '{col}': filled/handled {n_missing} missing values using '{rule}'")

    df = df.reset_index(drop=True)
    rows_after = len(df)
    if rows_after != rows_before:
        logger.info(f"Rows dropped due to 'drop_row' strategy: {rows_before - rows_after}")
    return df


def run_full_clean(df: pd.DataFrame, config: dict) -> pd.DataFrame:
    """Run the full clean sequence: dtypes -> missing values -> dedup."""
    df = coerce_dtypes(df, config.get("dtypes", {}))
    df = handle_missing_values(df, config.get("missing_value_strategy", {}))
    df = remove_duplicates(df, config.get("dedup_keys", []))
    return df
