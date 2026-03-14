"""
FastAPI application entry point — MongoDB Atlas backend.

Run locally:
    uvicorn backend.main:app --reload

Swagger UI: http://localhost:8000/docs
"""
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .database import get_db, ensure_indexes
from .routers import admin, products, votes

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)

app = FastAPI(
    title="Supermarket Product Availability API",
    description="Crowdsourced availability tracking with ML — MongoDB Atlas backend.",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(votes.router)
app.include_router(products.router)
app.include_router(admin.router)


@app.on_event("startup")
def startup():
    db = get_db()
    ensure_indexes(db)
    logging.getLogger(__name__).info("MongoDB indexes ensured.")


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logging.getLogger(__name__).exception("Unhandled error on %s", request.url)
    return JSONResponse(status_code=500, content={"detail": "Internal server error."})


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok", "db": "mongodb_atlas"}
