"""
MongoDB connection — replaces the SQLAlchemy/PostgreSQL setup.

Collections used
----------------
  stores                — store locations
  products              — product catalogue  (is_active flag)
  users                 — device fingerprints + role
  votes                 — one per user/product/store/day
  availability_snapshots— daily aggregated scores + ML output
  admin_actions         — audit log
  counters              — auto-increment integer ID sequences
"""
import os
from typing import Optional
from pymongo import MongoClient, ASCENDING, DESCENDING
from pymongo.database import Database

MONGODB_URL = os.getenv(
    "MONGODB_URL",
    "mongodb+srv://thevsami:thevsami@cluster0.97wyf.mongodb.net/?appName=Cluster0",
)

_client: Optional[MongoClient] = None


def get_client() -> MongoClient:
    global _client
    if _client is None:
        _client = MongoClient(MONGODB_URL)
    return _client


def get_db() -> Database:
    return get_client()["supermarket_availability"]


def ensure_indexes(db: Database) -> None:
    """Create all indexes — idempotent, safe to call on startup."""

    # votes: one per user/product/store per calendar day
    db.votes.create_index(
        [("product_id", ASCENDING), ("user_id", ASCENDING),
         ("store_id", ASCENDING), ("vote_date", ASCENDING)],
        unique=True, name="uq_vote_daily",
    )
    db.votes.create_index(
        [("product_id", ASCENDING), ("store_id", ASCENDING)],
        name="idx_votes_product_store",
    )
    db.votes.create_index([("voted_at", DESCENDING)], name="idx_votes_voted_at")

    # snapshots: one per product/store/date
    db.availability_snapshots.create_index(
        [("product_id", ASCENDING), ("store_id", ASCENDING),
         ("snapshot_date", ASCENDING)],
        unique=True, name="uq_snapshot",
    )
    db.availability_snapshots.create_index(
        [("product_id", ASCENDING), ("store_id", ASCENDING),
         ("snapshot_date", DESCENDING)],
        name="idx_snapshot_lookup",
    )

    # products / users
    db.products.create_index([("is_active", ASCENDING)], name="idx_product_active")
    db.products.create_index([("barcode", ASCENDING)], unique=True,
                             sparse=True, name="uq_barcode")
    db.users.create_index([("device_id", ASCENDING)], unique=True,
                          name="uq_device_id")


def next_id(db: Database, name: str) -> int:
    """Return next auto-incremented integer ID for the given sequence name."""
    result = db.counters.find_one_and_update(
        {"_id": name},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=True,
    )
    return result["seq"]
