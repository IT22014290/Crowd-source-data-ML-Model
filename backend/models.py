"""
MongoDB document helpers — replaces SQLAlchemy ORM models.
Documents are plain Python dicts stored in MongoDB collections.
"""
from datetime import datetime, date, timezone
from typing import Optional


def _str_date(d) -> str:
    if isinstance(d, datetime):
        return d.date().isoformat()
    if isinstance(d, date):
        return d.isoformat()
    return str(d) if d else date.today().isoformat()


def new_store(id: int, name: str, address: str = "", city: str = "",
              country: str = "", latitude: float = 0.0,
              longitude: float = 0.0) -> dict:
    return {
        "id": id, "name": name, "address": address,
        "city": city, "country": country,
        "latitude": latitude, "longitude": longitude,
        "created_at": datetime.now(timezone.utc),
    }


def new_product(id: int, name: str, barcode: Optional[str] = None,
                category: Optional[str] = None,
                image_url: Optional[str] = None) -> dict:
    return {
        "id": id, "name": name, "barcode": barcode,
        "category": category, "image_url": image_url,
        "is_active": True, "deactivated_at": None,
        "created_at": datetime.now(timezone.utc),
    }


def new_user(id: int, device_id: str, role: str = "user") -> dict:
    return {
        "id": id, "device_id": device_id, "role": role,
        "created_at": datetime.now(timezone.utc),
    }


def new_vote(id: int, product_id: int, user_id: int, store_id: int,
             vote: int, voted_at: datetime) -> dict:
    return {
        "id": id, "product_id": product_id, "user_id": user_id,
        "store_id": store_id, "vote": vote,
        "voted_at": voted_at,
        "vote_date": voted_at.date().isoformat(),
    }


def new_snapshot(product_id: int, store_id: int, snapshot_date,
                 yes_count: int, no_count: int, total_votes: int,
                 vote_ratio: Optional[float], rule_status: str,
                 ml_probability: Optional[float] = None,
                 ml_status: Optional[str] = None) -> dict:
    return {
        "product_id": product_id, "store_id": store_id,
        "snapshot_date": _str_date(snapshot_date),
        "yes_count": yes_count, "no_count": no_count,
        "total_votes": total_votes, "vote_ratio": vote_ratio,
        "rule_status": rule_status,
        "ml_probability": ml_probability, "ml_status": ml_status,
        "created_at": datetime.now(timezone.utc),
    }
