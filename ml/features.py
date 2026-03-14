"""
Feature engineering for the availability ML model.

Raw input columns expected in a pandas DataFrame
-------------------------------------------------
  product_id        int
  store_id          int
  snapshot_date     datetime / date string
  yes_count         int
  no_count          int
  total_votes       int
  vote_ratio        float   (yes_count / total_votes)
  label             int     (1 = AVAILABLE, 0 = UNAVAILABLE)   ← training only
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# Store metadata — in production, load from DB; here we keep a simple mapping.
# latitude / longitude used to encode geographic context.
STORE_META: dict[int, dict] = {
    # store_id → {lat, lon}
    # Populated from DB at runtime via build_store_meta()
}


def build_store_meta(store_rows: list[dict]) -> None:
    """Populate STORE_META from DB query results."""
    for row in store_rows:
        STORE_META[row["id"]] = {
            "lat": row.get("latitude", 0.0) or 0.0,
            "lon": row.get("longitude", 0.0) or 0.0,
        }


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Transform raw snapshot rows into the feature matrix used by the model.

    Returns a DataFrame with columns:
        yes_count, no_count, total_votes, vote_ratio,
        hour_of_day, day_of_week, is_weekend,
        store_lat, store_lon,
        rolling_ratio_7d      ← 7-day rolling avg vote_ratio per product/store
        days_since_last_vote  ← staleness signal
        trend                 ← direction of vote_ratio change (last 2 snapshots)
    """
    df = df.copy()

    # ── Temporal features ────────────────────────────────────────────────────
    df["snapshot_date"] = pd.to_datetime(df["snapshot_date"])
    df["hour_of_day"]   = df["snapshot_date"].dt.hour       # 0–23
    df["day_of_week"]   = df["snapshot_date"].dt.dayofweek  # Mon=0, Sun=6
    df["is_weekend"]    = (df["day_of_week"] >= 5).astype(int)

    # ── Store geographic encoding ─────────────────────────────────────────────
    df["store_lat"] = df["store_id"].map(lambda sid: STORE_META.get(sid, {}).get("lat", 0.0))
    df["store_lon"] = df["store_id"].map(lambda sid: STORE_META.get(sid, {}).get("lon", 0.0))

    # ── Rolling ratio (7-day window per product/store) ────────────────────────
    df = df.sort_values(["product_id", "store_id", "snapshot_date"])
    df["rolling_ratio_7d"] = (
        df.groupby(["product_id", "store_id"])["vote_ratio"]
        .transform(lambda s: s.shift(1).rolling(7, min_periods=1).mean())
        .fillna(df["vote_ratio"])
    )

    # ── Staleness: days since any vote was cast ───────────────────────────────
    today = pd.Timestamp.now(tz="UTC").normalize().tz_localize(None)
    df["days_since_last_vote"] = (today - df["snapshot_date"].dt.tz_localize(None)).dt.days.clip(0)

    # ── Trend: change in vote_ratio vs previous snapshot ─────────────────────
    df["prev_ratio"] = df.groupby(["product_id", "store_id"])["vote_ratio"].shift(1)
    df["trend"]      = (df["vote_ratio"] - df["prev_ratio"]).fillna(0.0)

    # ── Fill any remaining NAs ────────────────────────────────────────────────
    df["vote_ratio"] = df["vote_ratio"].fillna(0.5)

    return df


FEATURE_COLS = [
    "yes_count",
    "no_count",
    "total_votes",
    "vote_ratio",
    "hour_of_day",
    "day_of_week",
    "is_weekend",
    "store_lat",
    "store_lon",
    "rolling_ratio_7d",
    "days_since_last_vote",
    "trend",
]

TARGET_COL = "label"
