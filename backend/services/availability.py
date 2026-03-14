"""
Vote aggregation and rule-based availability scoring — MongoDB version.
"""
from __future__ import annotations

import logging
from datetime import date, datetime, timezone
from typing import Optional

from pymongo.database import Database

from ..models import new_snapshot

logger = logging.getLogger(__name__)

AVAILABLE_THRESHOLD   = 0.6
UNAVAILABLE_THRESHOLD = 0.4
MIN_VOTES_REQUIRED    = 3


def _rule_status(vote_ratio: float, total_votes: int) -> str:
    if total_votes < MIN_VOTES_REQUIRED:
        return "UNKNOWN"
    if vote_ratio >= AVAILABLE_THRESHOLD:
        return "AVAILABLE"
    if vote_ratio < UNAVAILABLE_THRESHOLD:
        return "UNAVAILABLE"
    return "UNKNOWN"


# ── Aggregation ───────────────────────────────────────────────────────────────

def aggregate_votes(db: Database, product_id: int, store_id: int,
                    target_date: Optional[date] = None) -> dict:
    if target_date is None:
        target_date = date.today()

    date_str = target_date.isoformat()

    pipeline = [
        {"$match": {
            "product_id": product_id,
            "store_id":   store_id,
            "vote_date":  date_str,
        }},
        {"$group": {"_id": "$vote", "count": {"$sum": 1}}},
    ]
    counts = {row["_id"]: row["count"]
              for row in db.votes.aggregate(pipeline)}

    yes   = counts.get(1, 0)
    no    = counts.get(0, 0)
    total = yes + no
    ratio = (yes / total) if total > 0 else None

    return {
        "yes_count":   yes,
        "no_count":    no,
        "total_votes": total,
        "vote_ratio":  ratio,
        "rule_status": _rule_status(ratio if ratio is not None else 0.0, total),
    }


def upsert_snapshot(db: Database, product_id: int, store_id: int,
                    target_date: Optional[date] = None,
                    ml_probability: Optional[float] = None) -> dict:
    if target_date is None:
        target_date = date.today()

    agg      = aggregate_votes(db, product_id, store_id, target_date)
    date_str = target_date.isoformat()

    ml_status: Optional[str] = None
    if ml_probability is not None:
        ml_status = _rule_status(ml_probability, agg["total_votes"])

    doc = new_snapshot(
        product_id=product_id, store_id=store_id,
        snapshot_date=target_date,
        yes_count=agg["yes_count"], no_count=agg["no_count"],
        total_votes=agg["total_votes"], vote_ratio=agg["vote_ratio"],
        rule_status=agg["rule_status"],
        ml_probability=ml_probability, ml_status=ml_status,
    )

    db.availability_snapshots.update_one(
        {"product_id": product_id, "store_id": store_id,
         "snapshot_date": date_str},
        {"$set": doc},
        upsert=True,
    )

    snapshot = db.availability_snapshots.find_one(
        {"product_id": product_id, "store_id": store_id,
         "snapshot_date": date_str}
    )

    if agg["rule_status"] == "UNAVAILABLE":
        _deactivate_product(db, product_id)

    return snapshot


def get_latest_snapshot(db: Database, product_id: int,
                        store_id: int) -> Optional[dict]:
    return db.availability_snapshots.find_one(
        {"product_id": product_id, "store_id": store_id},
        sort=[("snapshot_date", -1)],
    )


# ── Product lifecycle ──────────────────────────────────────────────────────────

def _deactivate_product(db: Database, product_id: int) -> None:
    product = db.products.find_one({"id": product_id})
    if product and product.get("is_active"):
        db.products.update_one(
            {"id": product_id},
            {"$set": {"is_active": False,
                      "deactivated_at": datetime.now(timezone.utc)}},
        )
        logger.warning("Product %s auto-deactivated (UNAVAILABLE).", product_id)


def reactivate_product(db: Database, product_id: int, admin_id: int) -> dict:
    product = db.products.find_one({"id": product_id})
    if not product:
        raise ValueError(f"Product {product_id} not found.")
    db.products.update_one(
        {"id": product_id},
        {"$set": {"is_active": True, "deactivated_at": None}},
    )
    logger.info("Product %s reactivated by admin %s.", product_id, admin_id)
    return db.products.find_one({"id": product_id})
