"""
Inference wrapper — loaded once at API startup, called per request.
"""
from __future__ import annotations

import logging
import os
from functools import lru_cache
from pathlib import Path
from typing import Optional

import joblib
import numpy as np
import pandas as pd

from ml.features import engineer_features, FEATURE_COLS

logger = logging.getLogger(__name__)

MODEL_PATH = os.getenv(
    "MODEL_PATH",
    str(Path(__file__).resolve().parents[1] / "models" / "availability_model_latest.joblib"),
)


@lru_cache(maxsize=1)
def _load_model() -> dict:
    if not Path(MODEL_PATH).exists():
        logger.warning("Model file not found at %s — predictions will be unavailable.", MODEL_PATH)
        return {}
    meta = joblib.load(MODEL_PATH)
    logger.info("Loaded model '%s' (test AUC=%.4f)", meta["model_name"], meta["test_auc"])
    return meta


def predict_probability(snapshot_row: dict) -> Optional[float]:
    """
    Given a single snapshot row (dict), return P(product is available).

    Parameters
    ----------
    snapshot_row : dict
        Keys must include all raw snapshot fields expected by engineer_features().
        Minimal required: product_id, store_id, snapshot_date, yes_count, no_count,
                          total_votes, vote_ratio

    Returns
    -------
    float | None  — probability in [0, 1], or None if model not loaded.
    """
    meta = _load_model()
    if not meta:
        return None

    df  = pd.DataFrame([snapshot_row])
    df  = engineer_features(df)

    # Align feature columns in correct order
    missing = [c for c in FEATURE_COLS if c not in df.columns]
    for col in missing:
        df[col] = 0.0

    X    = df[FEATURE_COLS].values.astype(float)
    prob = float(meta["pipeline"].predict_proba(X)[0, 1])
    return prob


def batch_predict(snapshot_rows: list[dict]) -> list[Optional[float]]:
    """Batch version of predict_probability."""
    meta = _load_model()
    if not meta:
        return [None] * len(snapshot_rows)

    df   = pd.DataFrame(snapshot_rows)
    df   = engineer_features(df)

    missing = [c for c in FEATURE_COLS if c not in df.columns]
    for col in missing:
        df[col] = 0.0

    X     = df[FEATURE_COLS].values.astype(float)
    probs = meta["pipeline"].predict_proba(X)[:, 1]
    return probs.tolist()


def reload_model() -> None:
    """Force reload the model from disk (call after retraining)."""
    _load_model.cache_clear()
    _load_model()
    logger.info("Model reloaded from disk.")
