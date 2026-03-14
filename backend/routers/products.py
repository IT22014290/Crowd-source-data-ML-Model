"""
GET /products             — list active products
GET /products/{id}/availability  — availability for a product at a store
"""
from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from pymongo.database import Database

from ..database import get_db
from ..schemas import AvailabilityResponse, ProductResponse
from ..services.availability import get_latest_snapshot, upsert_snapshot
from ml.predict import predict_probability

router = APIRouter(prefix="/products", tags=["products"])


def _get_db() -> Database:
    return get_db()


@router.get("/", response_model=list[ProductResponse])
def list_active_products(
    category: Optional[str] = Query(None),
    db: Database = Depends(_get_db),
):
    query: dict = {"is_active": True}
    if category:
        query["category"] = category
    products = list(db.products.find(query, {"_id": 0}))
    return products


@router.get("/{product_id}/availability", response_model=AvailabilityResponse)
def get_product_availability(
    product_id: int,
    store_id: int = Query(...),
    db: Database = Depends(_get_db),
):
    product = db.products.find_one({"id": product_id})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")

    snapshot = get_latest_snapshot(db, product_id, store_id)

    if snapshot is None or snapshot.get("ml_probability") is None:
        row = {
            "product_id":    product_id,
            "store_id":      store_id,
            "snapshot_date": snapshot["snapshot_date"] if snapshot else date.today(),
            "yes_count":     snapshot["yes_count"]   if snapshot else 0,
            "no_count":      snapshot["no_count"]    if snapshot else 0,
            "total_votes":   snapshot["total_votes"] if snapshot else 0,
            "vote_ratio":    snapshot["vote_ratio"]  if snapshot else 0.5,
        }
        ml_prob  = predict_probability(row)
        snapshot = upsert_snapshot(db, product_id, store_id,
                                   ml_probability=ml_prob)

    return AvailabilityResponse(
        product_id=snapshot["product_id"],
        store_id=snapshot["store_id"],
        yes_count=snapshot["yes_count"],
        no_count=snapshot["no_count"],
        total_votes=snapshot["total_votes"],
        vote_ratio=snapshot.get("vote_ratio"),
        rule_status=snapshot.get("rule_status") or "UNKNOWN",
        ml_probability=snapshot.get("ml_probability"),
        ml_status=snapshot.get("ml_status"),
        snapshot_date=snapshot["snapshot_date"],
    )
