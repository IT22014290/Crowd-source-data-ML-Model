"""
POST /votes  — submit a user vote
"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pymongo.database import Database
from pymongo.errors import DuplicateKeyError

from ..database import get_db, next_id
from ..models import new_vote
from ..schemas import VoteResponse, VoteSubmit
from ..services.availability import upsert_snapshot
from ml.predict import predict_probability

router = APIRouter(prefix="/votes", tags=["votes"])


def _get_db() -> Database:
    return get_db()


def _get_or_create_user(db: Database, device_id: str) -> dict:
    user = db.users.find_one({"device_id": device_id})
    if user is None:
        uid  = next_id(db, "users")
        user = {"id": uid, "device_id": device_id, "role": "user"}
        db.users.insert_one(user)
    return user


@router.post("/", response_model=VoteResponse, status_code=status.HTTP_201_CREATED)
def submit_vote(
    payload: VoteSubmit,
    x_device_id: str = Header(..., alias="X-Device-ID"),
    db: Database = Depends(_get_db),
):
    product = db.products.find_one({"id": payload.product_id})
    if not product:
        raise HTTPException(status_code=404, detail="Product not found.")
    store = db.stores.find_one({"id": payload.store_id})
    if not store:
        raise HTTPException(status_code=404, detail="Store not found.")

    user = _get_or_create_user(db, x_device_id)

    now  = datetime.now(timezone.utc)
    vote = new_vote(
        id=next_id(db, "votes"),
        product_id=payload.product_id,
        user_id=user["id"],
        store_id=payload.store_id,
        vote=payload.vote,
        voted_at=now,
    )

    try:
        db.votes.insert_one(vote)
    except DuplicateKeyError:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already voted for this product today.",
        )

    snapshot_row = {
        "product_id":    payload.product_id,
        "store_id":      payload.store_id,
        "snapshot_date": now,
        "yes_count":     0,
        "no_count":      0,
        "total_votes":   0,
        "vote_ratio":    0.5,
    }
    ml_prob = predict_probability(snapshot_row)
    upsert_snapshot(db, payload.product_id, payload.store_id,
                    ml_probability=ml_prob)

    return VoteResponse(
        id=vote["id"],
        product_id=vote["product_id"],
        user_id=vote["user_id"],
        store_id=vote["store_id"],
        vote=vote["vote"],
        voted_at=vote["voted_at"],
    )
