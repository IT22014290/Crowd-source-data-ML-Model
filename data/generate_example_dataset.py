"""
Generate a synthetic training dataset that matches the CSV format
expected by ml/train.py.

Usage:
    python data/generate_example_dataset.py

Output:
    data/snapshots.csv   — training data (labelled)
    data/README_dataset.txt — field descriptions
"""
from __future__ import annotations

import random
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

RANDOM_SEED = 42
rng = np.random.default_rng(RANDOM_SEED)
random.seed(RANDOM_SEED)

# ── Config ────────────────────────────────────────────────────────────────────
N_PRODUCTS  = 50
N_STORES    = 10
N_DAYS      = 90       # simulate 90 days of history
OUT_DIR     = Path(__file__).parent


def generate_dataset() -> pd.DataFrame:
    rows = []
    today = date.today()

    for product_id in range(1, N_PRODUCTS + 1):
        for store_id in range(1, N_STORES + 1):
            # Each product/store pair has a "true" base availability probability
            true_avail = rng.beta(a=5, b=2)   # skewed towards available

            prev_ratio = true_avail
            for day_offset in range(N_DAYS, 0, -1):
                snapshot_date = today - timedelta(days=day_offset)

                # Simulate realistic vote counts (0–20 votes per day)
                total_votes = int(rng.integers(0, 20))
                if total_votes == 0:
                    continue

                # Add noise: availability drifts over time
                noisy_avail = np.clip(true_avail + rng.normal(0, 0.05), 0.05, 0.95)
                yes_count   = int(rng.binomial(total_votes, noisy_avail))
                no_count    = total_votes - yes_count
                vote_ratio  = yes_count / total_votes if total_votes > 0 else None

                # Label: 1 if truly available, 0 if not
                # Use rule-based label so model can learn from existing logic
                if vote_ratio is None or total_votes < 3:
                    label = None
                elif vote_ratio >= 0.6:
                    label = 1
                elif vote_ratio < 0.4:
                    label = 0
                else:
                    label = None  # UNKNOWN rows excluded from training

                rows.append({
                    "product_id":    product_id,
                    "store_id":      store_id,
                    "snapshot_date": snapshot_date.isoformat(),
                    "yes_count":     yes_count,
                    "no_count":      no_count,
                    "total_votes":   total_votes,
                    "vote_ratio":    vote_ratio,
                    # Store location (fake lat/lon bucketed by store_id)
                    "store_lat":     40.0 + store_id * 0.5,
                    "store_lon":    -74.0 + store_id * 0.3,
                    "label":         label,
                })

                prev_ratio = vote_ratio if vote_ratio is not None else prev_ratio

    df = pd.DataFrame(rows)
    df = df.dropna(subset=["label"])
    df["label"] = df["label"].astype(int)
    return df


def write_readme() -> None:
    readme = """\
Dataset: snapshots.csv
======================
Each row represents one daily aggregated vote snapshot for a product in a store.

Columns
-------
product_id      : int   — unique product identifier
store_id        : int   — unique store identifier
snapshot_date   : str   — ISO date (YYYY-MM-DD) of the snapshot
yes_count       : int   — number of YES (available) votes on this day
no_count        : int   — number of NO (unavailable) votes on this day
total_votes     : int   — yes_count + no_count
vote_ratio      : float — yes_count / total_votes  (null if total_votes = 0)
store_lat       : float — store latitude
store_lon       : float — store longitude
label           : int   — 1 = AVAILABLE, 0 = UNAVAILABLE
                          (rows with UNKNOWN status are excluded)

Feature engineering (applied in ml/features.py):
  hour_of_day         — hour extracted from snapshot_date
  day_of_week         — weekday index (Mon=0)
  is_weekend          — 1 if Sat/Sun
  rolling_ratio_7d    — 7-day trailing average of vote_ratio per product/store
  days_since_last_vote— staleness of the snapshot
  trend               — change in vote_ratio vs previous day
"""
    (OUT_DIR / "README_dataset.txt").write_text(readme)


if __name__ == "__main__":
    df = generate_dataset()
    out_path = OUT_DIR / "snapshots.csv"
    df.to_csv(out_path, index=False)
    write_readme()

    print(f"Generated {len(df):,} rows → {out_path}")
    print(df["label"].value_counts().rename({1: "AVAILABLE", 0: "UNAVAILABLE"}))
    print(df.head(10).to_string())
