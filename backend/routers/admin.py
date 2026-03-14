"""
Admin-only endpoints.
"""
import logging
import subprocess
import sys
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, status
from pymongo.database import Database

from ..database import get_db, next_id
from ..schemas import AdminActionResponse, AdminReactivateRequest, ProductResponse
from ..services.availability import reactivate_product

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/admin", tags=["admin"])


def _get_db() -> Database:
    return get_db()


def _require_admin(
    x_admin_token: str = Header(..., alias="X-Admin-Token"),
    db: Database = Depends(_get_db),
) -> dict:
    admin = db.users.find_one({"device_id": x_admin_token, "role": "admin"})
    if not admin:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail="Admin access required.")
    return admin


@router.get("/products/inactive", response_model=list[ProductResponse])
def list_inactive_products(
    db: Database = Depends(_get_db),
    admin: dict = Depends(_require_admin),
):
    return list(db.products.find({"is_active": False}, {"_id": 0}))


@router.post("/products/{product_id}/reactivate",
             response_model=AdminActionResponse)
def reactivate(
    product_id: int,
    payload: AdminReactivateRequest,
    db: Database = Depends(_get_db),
    admin: dict = Depends(_require_admin),
):
    try:
        reactivate_product(db, product_id, admin["id"])
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    now = datetime.now(timezone.utc)
    log = {
        "id":         next_id(db, "admin_actions"),
        "admin_id":   admin["id"],
        "action":     "reactivate_product",
        "product_id": product_id,
        "notes":      payload.notes,
        "created_at": now,
    }
    db.admin_actions.insert_one(log)

    return AdminActionResponse(
        action=log["action"],
        product_id=product_id,
        admin_id=admin["id"],
        notes=log["notes"],
        created_at=now,
    )


@router.post("/ml/retrain", status_code=status.HTTP_202_ACCEPTED)
def trigger_retrain(
    background_tasks: BackgroundTasks,
    data_path: str = "data/snapshots.csv",
    model_dir: str = "models/",
    admin: dict = Depends(_require_admin),
):
    def _run():
        logger.info("Background retrain started …")
        result = subprocess.run(
            [sys.executable, "-m", "ml.train",
             "--data", data_path, "--out", model_dir],
            capture_output=True, text=True,
        )
        if result.returncode == 0:
            from ml.predict import reload_model
            reload_model()
            logger.info("Retrain complete. Model reloaded.")
        else:
            logger.error("Retrain failed:\n%s", result.stderr)

    background_tasks.add_task(_run)
    return {"status": "retrain_started", "data_path": data_path}
