from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.data import DataListResponse, ProcessedDataResponse
from app.services.data_service import DataService

router = APIRouter()


@router.get("/data", response_model=DataListResponse)
def get_processed_data(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    customer_id: str | None = Query(default=None),
    category: str | None = Query(default=None),
    status: str | None = Query(default=None),
    min_amount: float | None = Query(default=None, ge=0),
    max_amount: float | None = Query(default=None, ge=0),
    db: Session = Depends(get_db),
) -> DataListResponse:
    """
    Retrieve processed transaction data with optional filters.

    Supports pagination, customer/category/status filtering, and amount ranges.
    """
    service = DataService(db)
    return service.get_processed_data(
        page=page,
        page_size=page_size,
        customer_id=customer_id,
        category=category,
        status=status,
        min_amount=min_amount,
        max_amount=max_amount,
    )


@router.get("/data/{record_id}", response_model=ProcessedDataResponse)
def get_processed_record(record_id: int, db: Session = Depends(get_db)) -> ProcessedDataResponse:
    """Retrieve a single processed record by ID."""
    service = DataService(db)
    record = service.get_by_id(record_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Processed record {record_id} not found",
        )
    return record
