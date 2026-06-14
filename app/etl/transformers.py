from datetime import datetime, timezone

from app.db.models import ProcessedTransaction
from app.etl.validators import DataValidationError, parse_transaction_date
from app.schemas.ingest import TransactionPayload


def transform_to_processed(
    validated: TransactionPayload, raw_data_id: int
) -> ProcessedTransaction:
    """Transform validated payload into a ProcessedTransaction ORM object."""
    transaction_date = parse_transaction_date(validated.transaction_date)
    if transaction_date is None:
        transaction_date = datetime.now(timezone.utc)

    return ProcessedTransaction(
        raw_data_id=raw_data_id,
        customer_id=validated.customer_id.strip(),
        transaction_id=validated.transaction_id.strip(),
        amount=validated.amount,
        currency=validated.currency,
        category=_normalize_category(validated.category),
        transaction_date=transaction_date,
        status=validated.status.lower(),
        metadata_=validated.metadata,
    )


def _normalize_category(category: str | None) -> str | None:
    if category is None:
        return None
    return category.strip().lower().replace(" ", "_")
