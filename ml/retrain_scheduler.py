"""
Periodic model retraining scheduler.

Two modes:
  1. Standalone cron-style loop  (python -m ml.retrain_scheduler)
  2. Called from a system cron   (python -m ml.retrain_scheduler --once)

The script:
  a. Pulls the latest snapshot data from PostgreSQL.
  b. Dumps it to a CSV.
  c. Calls ml.train.train() to retrain and save the best model.
  d. Hot-reloads the model in the running API via an HTTP call (optional).

Environment variables
---------------------
  DATABASE_URL   — PostgreSQL DSN
  MODEL_DIR      — where to write model artefacts  (default: models/)
  DATA_DIR       — where to dump training CSV       (default: data/)
  RETRAIN_EVERY  — seconds between retrains         (default: 86400 = daily)
  API_BASE_URL   — if set, POST /admin/ml/retrain after training
  ADMIN_TOKEN    — X-Admin-Token header value for the API call
"""
from __future__ import annotations

import argparse
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

from ml.train import train

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
logger = logging.getLogger("retrain_scheduler")

DATABASE_URL  = os.getenv("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/supermarket_availability")
MODEL_DIR     = os.getenv("MODEL_DIR",    "models/")
DATA_DIR      = os.getenv("DATA_DIR",     "data/")
RETRAIN_EVERY = int(os.getenv("RETRAIN_EVERY", str(60 * 60 * 24)))  # 1 day


# ── Data extraction ────────────────────────────────────────────────────────────

SNAPSHOT_QUERY = text("""
    SELECT
        s.product_id,
        s.store_id,
        s.snapshot_date,
        s.yes_count,
        s.no_count,
        s.total_votes,
        s.vote_ratio,
        st.latitude  AS store_lat,
        st.longitude AS store_lon,
        -- Label: derive from rule_status (exclude UNKNOWN rows)
        CASE
            WHEN s.rule_status = 'AVAILABLE'   THEN 1
            WHEN s.rule_status = 'UNAVAILABLE' THEN 0
            ELSE NULL
        END AS label
    FROM   availability_snapshots s
    JOIN   stores st ON st.id = s.store_id
    WHERE  s.rule_status IN ('AVAILABLE', 'UNAVAILABLE')
    ORDER  BY s.snapshot_date DESC
""")


def fetch_training_data(engine) -> pd.DataFrame:
    with engine.connect() as conn:
        df = pd.read_sql(SNAPSHOT_QUERY, conn)
    logger.info("Fetched %d labelled snapshot rows from DB.", len(df))
    return df


# ── Retrain job ────────────────────────────────────────────────────────────────

def run_retrain_job() -> None:
    logger.info("── Retrain job started at %s ──", datetime.now(timezone.utc).isoformat())

    engine = create_engine(DATABASE_URL)

    # 1. Pull latest data
    df = fetch_training_data(engine)
    if len(df) < 50:
        logger.warning("Only %d rows available — skipping retrain (need ≥ 50).", len(df))
        return

    # 2. Dump CSV for reproducibility / debugging
    Path(DATA_DIR).mkdir(parents=True, exist_ok=True)
    ts       = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    csv_path = os.path.join(DATA_DIR, f"snapshots_{ts}.csv")
    df.to_csv(csv_path, index=False)
    logger.info("Training data saved → %s", csv_path)

    # Also overwrite the "latest" alias so the API trainer CLI can always find it
    latest_csv = os.path.join(DATA_DIR, "snapshots.csv")
    df.to_csv(latest_csv, index=False)

    # 3. Train
    try:
        model_path = train(
            csv_path=latest_csv,
            output_dir=MODEL_DIR,
            model_name="auto",
        )
        logger.info("New model saved → %s", model_path)
    except Exception:
        logger.exception("Training failed — keeping existing model.")
        return

    # 4. Notify the running API to hot-reload (optional)
    api_url    = os.getenv("API_BASE_URL")
    admin_token = os.getenv("ADMIN_TOKEN")
    if api_url and admin_token:
        _notify_api(api_url, admin_token)

    logger.info("── Retrain job completed ──")


def _notify_api(api_base: str, token: str) -> None:
    try:
        import httpx
        resp = httpx.post(
            f"{api_base}/admin/ml/retrain",
            headers={"X-Admin-Token": token},
            timeout=10,
        )
        resp.raise_for_status()
        logger.info("API notified to reload model: %s", resp.json())
    except Exception:
        logger.warning("Could not notify API to reload model — it will reload on next request.")


# ── Entry point ────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(description="Retrain the availability model periodically.")
    parser.add_argument("--once", action="store_true", help="Run once and exit (for cron jobs).")
    args = parser.parse_args()

    if args.once:
        run_retrain_job()
        return

    logger.info("Scheduler started — retraining every %ds.", RETRAIN_EVERY)
    while True:
        run_retrain_job()
        next_run = time.time() + RETRAIN_EVERY
        logger.info("Next retrain at %s", datetime.fromtimestamp(next_run).isoformat())
        time.sleep(RETRAIN_EVERY)


if __name__ == "__main__":
    main()
