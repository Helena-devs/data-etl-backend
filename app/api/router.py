from fastapi import APIRouter

from app.api.routes import analytics, data, ingest

api_router = APIRouter()

api_router.include_router(ingest.router, tags=["Ingestion"])
api_router.include_router(data.router, tags=["Data"])
api_router.include_router(analytics.router, tags=["Analytics"])
