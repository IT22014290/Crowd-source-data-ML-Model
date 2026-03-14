"""
Pydantic request / response schemas.
"""
from datetime import datetime, date
from typing import Optional
from pydantic import BaseModel, Field, field_validator


# ── Votes ─────────────────────────────────────────────────────────────────────

class VoteSubmit(BaseModel):
    product_id: int
    store_id:   int
    vote:       int = Field(..., ge=0, le=1, description="1 = available, 0 = not available")

    @field_validator("vote")
    @classmethod
    def vote_must_be_binary(cls, v: int) -> int:
        if v not in (0, 1):
            raise ValueError("vote must be 0 or 1")
        return v


class VoteResponse(BaseModel):
    id:         int
    product_id: int
    user_id:    int
    store_id:   int
    vote:       int
    voted_at:   datetime

    model_config = {"from_attributes": True}


# ── Availability ──────────────────────────────────────────────────────────────

class AvailabilityResponse(BaseModel):
    product_id:     int
    store_id:       int
    yes_count:      int
    no_count:       int
    total_votes:    int
    vote_ratio:     Optional[float]
    rule_status:    str          # AVAILABLE | UNAVAILABLE | UNKNOWN
    ml_probability: Optional[float]
    ml_status:      Optional[str]
    snapshot_date:  date

    model_config = {"from_attributes": True}


# ── Products ──────────────────────────────────────────────────────────────────

class ProductResponse(BaseModel):
    id:        int
    name:      str
    barcode:   Optional[str]
    category:  Optional[str]
    image_url: Optional[str]
    is_active: bool

    model_config = {"from_attributes": True}


# ── Admin ─────────────────────────────────────────────────────────────────────

class AdminReactivateRequest(BaseModel):
    notes: Optional[str] = None


class AdminActionResponse(BaseModel):
    action:     str
    product_id: int
    admin_id:   int
    notes:      Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}
