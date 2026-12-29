"""
pipeline.py
-----------
Orchestrates the full flow: ingest -> validate -> clean -> validate again
-> load. Produces a summary report (dict + JSON file) that gives you
concrete before/after metrics -- exactly the kind of evidence you want
for a resume bullet or a portfolio README.
"""

import json
import logging
import os
import time
import yaml

from src.ingest import load_raw_data, profile_dataframe
from src.validate import check_required_columns, check_range_violations, check_dtype_failures
from src.clean import run_full_clean
from src.load import load_to_database, load_to_csv

logger = logging.getLogger("pipeline")


def load_config(config_path: str) -> dict:
    with open(config_path, "r") as f:
        return yaml.safe_load(f)


def run_pipeline(input_path: str, config_path: str) -> dict:
    start_time = time.time()
    config = load_config(config_path)

    logger.info(f"=== Starting pipeline for dataset '{config.get('dataset_name')}' ===")

    # 1. INGEST
    raw_df = load_raw_data(input_path)
    before_profile = profile_dataframe(raw_df)

    # 2. VALIDATE (pre-clean)
    missing_cols = check_required_columns(raw_df, config.get("required_columns", []))
    if missing_cols:
        raise ValueError(f"Aborting: required columns missing from input: {missing_cols}")

    dtype_failures_before = check_dtype_failures(raw_df, config.get("dtypes", {}))
    range_violations = check_range_violations(raw_df, config.get("validation_rules", {}))

    # 3. CLEAN
    clean_df = run_full_clean(raw_df, config)

    # 4. VALIDATE (post-clean)
    after_profile = profile_dataframe(clean_df)

    # 5. LOAD
    output_cfg = config.get("output", {})
    table_name = output_cfg.get("table_name", "cleaned_data")
    csv_path = output_cfg.get("clean_csv_path", "data/cleaned_output.csv")

    load_to_database(clean_df, table_name)
    load_to_csv(clean_df, csv_path)

    elapsed = round(time.time() - start_time, 2)

    # 6. SUMMARY REPORT
    summary = {
        "dataset_name": config.get("dataset_name"),
        "runtime_seconds": elapsed,
        "rows_before": before_profile["row_count"],
        "rows_after": after_profile["row_count"],
        "rows_removed": before_profile["row_count"] - after_profile["row_count"],
        "nulls_before": before_profile["total_nulls"],
        "nulls_after": after_profile["total_nulls"],
        "duplicate_rows_found": before_profile["duplicate_rows"],
        "dtype_coercion_failures_detected": dtype_failures_before,
        "range_violations_detected": range_violations,
        "output_table": table_name,
        "output_csv": csv_path,
    }

    os.makedirs("logs", exist_ok=True)
    report_path = "logs/last_run_summary.json"
    with open(report_path, "w") as f:
        json.dump(summary, f, indent=2)

    logger.info(f"=== Pipeline complete in {elapsed}s. Summary written to {report_path} ===")
    return summary
