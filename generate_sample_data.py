"""
generate_sample_data.py
------------------------
Generates a realistic MESSY sales dataset (nulls, duplicates, bad types,
out-of-range values) so you can immediately test the pipeline without
needing a real dataset. Run this first.
"""

import numpy as np
import pandas as pd
import random

random.seed(42)
np.random.seed(42)

N = 2000
regions = ["North", "South", "East", "West", None]
categories = ["Electronics", "Clothing", "Groceries", "Furniture", "Toys"]

rows = []
for i in range(N):
    order_id = i + 1
    customer_id = f"CUST{random.randint(1, 500):04d}"
    amount = round(np.random.exponential(scale=150), 2)

    # inject some bad/negative/extreme amounts
    if random.random() < 0.03:
        amount = -abs(amount)
    if random.random() < 0.01:
        amount = 5_000_000  # extreme outlier

    row = {
        "order_id": order_id,
        "customer_id": customer_id,
        "order_date": pd.Timestamp("2025-01-01") + pd.Timedelta(days=random.randint(0, 300)),
        "amount": amount,
        "region": random.choice(regions),
        "product_category": random.choice(categories),
    }
    rows.append(row)

df = pd.DataFrame(rows)

# Inject missing values
for col in ["amount", "region", "product_category", "customer_id"]:
    mask = df.sample(frac=0.05).index
    df.loc[mask, col] = None

# Inject some bad date strings
df["order_date"] = df["order_date"].astype(object)
bad_date_idx = df.sample(frac=0.02).index
df.loc[bad_date_idx, "order_date"] = "not_a_date"

# Inject duplicate rows (same order_id)
dupes = df.sample(frac=0.04).copy()
df = pd.concat([df, dupes], ignore_index=True)

# Inject a few completely duplicate order_ids with different data (data entry errors)
df = df.sample(frac=1.0, random_state=1).reset_index(drop=True)

import os
os.makedirs("data", exist_ok=True)
df.to_csv("data/raw_sales.csv", index=False)

print(f"Generated data/raw_sales.csv with {len(df)} rows (intentionally messy).")
print(f"Nulls per column:\n{df.isnull().sum()}")
print(f"Duplicate order_ids: {df['order_id'].duplicated().sum()}")
