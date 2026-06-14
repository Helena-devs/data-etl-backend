from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db.models import ProcessedTransaction
from app.schemas.data import DataListResponse, ProcessedDataResponse


class DataService:
    """Retrieves processed data with filtering and pagination."""

    def __init__(self, db: Session):
        self.db = db

    def get_processed_data(
        self,
        page: int = 1,
        page_size: int = 20,
        customer_id: str | None = None,
        category: str | None = None,
        status: str | None = None,
        min_amount: float | None = None,
        max_amount: float | None = None,
    ) -> DataListResponse:
        query = self.db.query(ProcessedTransaction)

        if customer_id:
            query = query.filter(ProcessedTransaction.customer_id == customer_id)
        if category:
            query = query.filter(ProcessedTransaction.category == category.lower())
        if status:
            query = query.filter(ProcessedTransaction.status == status.lower())
        if min_amount is not None:
            query = query.filter(ProcessedTransaction.amount >= min_amount)
        if max_amount is not None:
            query = query.filter(ProcessedTransaction.amount <= max_amount)

        total = query.with_entities(func.count(ProcessedTransaction.id)).scalar() or 0
        offset = (page - 1) * page_size

        items = (
            query.order_by(ProcessedTransaction.created_at.desc())
            .offset(offset)
            .limit(page_size)
            .all()
        )

        return DataListResponse(
            total=total,
            page=page,
            page_size=page_size,
            items=[ProcessedDataResponse.model_validate(item) for item in items],
        )

    def get_by_id(self, record_id: int) -> ProcessedDataResponse | None:
        record = (
            self.db.query(ProcessedTransaction)
            .filter(ProcessedTransaction.id == record_id)
            .first()
        )
        if not record:
            return None
        return ProcessedDataResponse.model_validate(record)
