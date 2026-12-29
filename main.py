"""
main.py
-------
CLI entry point.

Usage:
    python main.py --input data/raw_sales.csv --config config/dataset_config.yaml

Run generate_sample_data.py first if you don't have a file to test with:
    python generate_sample_data.py
    python main.py --input data/raw_sales.csv --config config/dataset_config.yaml
"""

import argparse
import logging
import os
import sys

from src.pipeline import run_pipeline


def setup_logging():
    os.makedirs("logs", exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        handlers=[
            logging.FileHandler("logs/pipeline.log"),
            logging.StreamHandler(sys.stdout),
        ],
    )


def main():
    parser = argparse.ArgumentParser(description="Automated Data Cleaning Pipeline")
    parser.add_argument("--input", required=True, help="Path to raw CSV/Excel file")
    parser.add_argument(
        "--config",
        default="config/dataset_config.yaml",
        help="Path to YAML config file (default: config/dataset_config.yaml)",
    )
    args = parser.parse_args()

    setup_logging()

    summary = run_pipeline(args.input, args.config)

    print("\n" + "=" * 60)
    print("PIPELINE SUMMARY")
    print("=" * 60)
    for key, value in summary.items():
        print(f"{key:35s}: {value}")
    print("=" * 60)


if __name__ == "__main__":
    main()
