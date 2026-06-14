from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.ingest import IngestRequest, IngestResponse
from app.services.ingestion_service import IngestionService

router = APIRouter()


@router.post("/ingest", response_model=IngestResponse, status_code=status.HTTP_201_CREATED)
def ingest_data(request: IngestRequest, db: Session = Depends(get_db)) -> IngestResponse:
    """
    Ingest a batch of JSON records and run the ETL pipeline.

    Accepts semi-structured transaction data and processes it into
    normalized PostgreSQL tables.
    """
    service = IngestionService(db)
    return service.ingest_batch(request)


@router.post("/ingest/retry/{record_id}")
def retry_failed_ingestion(record_id: int, db: Session = Depends(get_db)) -> dict:
    """Retry ETL processing for a previously failed raw record."""
    service = IngestionService(db)
    try:
        return service.retry_failed(record_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
