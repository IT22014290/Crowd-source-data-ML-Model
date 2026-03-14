"""
ML training pipeline for product availability prediction.

Usage
-----
  python -m ml.train --data data/snapshots.csv --out models/
  python -m ml.train --data data/snapshots.csv --out models/ --model random_forest

The script:
  1. Loads the snapshot CSV (or pulls from DB if --from-db is set)
  2. Engineers features
  3. Splits train / validation
  4. Trains logistic regression + random forest, picks the best by ROC-AUC
  5. Saves the pipeline (scaler + model) as a joblib file
  6. Prints a full classification report
"""
from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    classification_report,
    roc_auc_score,
    confusion_matrix,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

# local
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ml.features import engineer_features, FEATURE_COLS, TARGET_COL

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

MODEL_REGISTRY = {
    "logistic_regression": LogisticRegression(max_iter=500, class_weight="balanced"),
    "random_forest":       RandomForestClassifier(
                               n_estimators=200,
                               max_depth=10,
                               min_samples_leaf=5,
                               class_weight="balanced",
                               random_state=42,
                               n_jobs=-1,
                           ),
    "gradient_boosting":   GradientBoostingClassifier(
                               n_estimators=150,
                               learning_rate=0.05,
                               max_depth=4,
                               random_state=42,
                           ),
}


RAW_REQUIRED_COLS = {
    "product_id", "store_id", "snapshot_date",
    "yes_count", "no_count", "total_votes", "vote_ratio", TARGET_COL,
}

def load_data(csv_path: str) -> pd.DataFrame:
    df = pd.read_csv(csv_path, parse_dates=["snapshot_date"])
    missing = RAW_REQUIRED_COLS - set(df.columns)
    if missing:
        raise ValueError(f"CSV is missing columns: {missing}")
    logger.info("Loaded %d rows from %s", len(df), csv_path)
    return df


def build_pipeline(model_name: str) -> Pipeline:
    estimator = MODEL_REGISTRY[model_name]
    return Pipeline([
        ("scaler", StandardScaler()),
        ("clf",    estimator),
    ])


def evaluate(pipeline: Pipeline, X: np.ndarray, y: np.ndarray, label: str) -> float:
    preds  = pipeline.predict(X)
    probas = pipeline.predict_proba(X)[:, 1]
    auc    = roc_auc_score(y, probas)

    logger.info("── %s ─────────────────────────────────────", label)
    logger.info("ROC-AUC: %.4f", auc)
    logger.info("\n%s", classification_report(y, preds, target_names=["UNAVAILABLE", "AVAILABLE"]))
    logger.info("Confusion matrix:\n%s", confusion_matrix(y, preds))
    return auc


def train(
    csv_path: str,
    output_dir: str,
    model_name: str = "auto",
    test_size: float = 0.2,
) -> str:
    """
    Full training run. Returns path to the saved model file.
    """
    Path(output_dir).mkdir(parents=True, exist_ok=True)

    # 1. Load & engineer features
    raw = load_data(csv_path)
    df  = engineer_features(raw)

    # Drop rows with unknown label
    df = df[df[TARGET_COL].notna()].copy()
    X  = df[FEATURE_COLS].values.astype(float)
    y  = df[TARGET_COL].values.astype(int)

    logger.info("Feature matrix shape: %s | Label distribution: %s",
                X.shape, dict(zip(*np.unique(y, return_counts=True))))

    # 2. Train/test split (stratified)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=42, stratify=y
    )

    # 3. Select model
    candidates = list(MODEL_REGISTRY) if model_name == "auto" else [model_name]
    best_auc, best_name, best_pipeline = -1.0, "", None

    for name in candidates:
        logger.info("Training %s …", name)
        pipe = build_pipeline(name)
        pipe.fit(X_train, y_train)

        # 5-fold CV on training set
        cv_scores = cross_val_score(
            pipe, X_train, y_train,
            cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=42),
            scoring="roc_auc",
        )
        logger.info("%s  CV ROC-AUC: %.4f ± %.4f", name, cv_scores.mean(), cv_scores.std())

        test_auc = evaluate(pipe, X_test, y_test, f"{name} / test")

        if test_auc > best_auc:
            best_auc, best_name, best_pipeline = test_auc, name, pipe

    logger.info("Best model: %s  (test ROC-AUC=%.4f)", best_name, best_auc)

    # 4. Retrain best model on ALL data
    best_pipeline.fit(X, y)

    # 5. Persist
    model_path = os.path.join(output_dir, f"availability_model_{best_name}.joblib")
    meta = {
        "pipeline":    best_pipeline,
        "feature_cols": FEATURE_COLS,
        "model_name":  best_name,
        "test_auc":    best_auc,
    }
    joblib.dump(meta, model_path)
    logger.info("Model saved → %s", model_path)

    # Also save a stable alias so the API always loads the same file name
    alias = os.path.join(output_dir, "availability_model_latest.joblib")
    joblib.dump(meta, alias)
    logger.info("Alias saved  → %s", alias)

    return model_path


# ── CLI ────────────────────────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Train the availability prediction model.")
    p.add_argument("--data",  required=True, help="Path to snapshot CSV")
    p.add_argument("--out",   default="models/", help="Output directory for model files")
    p.add_argument("--model", default="auto",
                   choices=["auto"] + list(MODEL_REGISTRY),
                   help="Model to train (default: auto = pick best)")
    p.add_argument("--test-size", type=float, default=0.2,
                   help="Fraction of data held out for evaluation")
    return p.parse_args()


if __name__ == "__main__":
    args = parse_args()
    train(
        csv_path=args.data,
        output_dir=args.out,
        model_name=args.model,
        test_size=args.test_size,
    )
