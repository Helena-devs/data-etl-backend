from datetime import datetime
from typing import Any

from pydantic import ValidationError

from app.schemas.ingest import TransactionPayload


class DataValidationError(Exception):
    """Raised when incoming data fails validation."""

    def __init__(self, message: str, errors: list[dict[str, Any]] | None = None):
        super().__init__(message)
        self.errors = errors or []


def validate_transaction_payload(payload: dict[str, Any]) -> TransactionPayload:
    """
    Validate and normalize a raw transaction payload.

    Supports flexible field aliases for semi-structured input.
    """
    normalized = _normalize_payload(payload)

    try:
        return TransactionPayload.model_validate(normalized)
    except ValidationError as exc:
        raise DataValidationError(
            message="Transaction payload validation failed",
            errors=exc.errors(),
        ) from exc


def _normalize_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Map common semi-structured field names to canonical schema."""
    field_aliases = {
        "transaction_id": ["transaction_id", "txn_id", "id", "transactionId"],
        "customer_id": ["customer_id", "customerId", "user_id", "userId"],
        "amount": ["amount", "value", "total", "price"],
        "currency": ["currency", "currency_code", "currencyCode"],
        "category": ["category", "type", "product_category"],
        "transaction_date": [
            "transaction_date",
            "date",
            "timestamp",
            "created_at",
            "transactionDate",
        ],
        "status": ["status", "state"],
        "metadata": ["metadata", "meta", "extra", "attributes"],
    }

    normalized: dict[str, Any] = {}
    for canonical, aliases in field_aliases.items():
        for alias in aliases:
            if alias in payload and payload[alias] is not None:
                normalized[canonical] = payload[alias]
                break

    return normalized


def parse_transaction_date(value: datetime | str | None) -> datetime | None:
    """Parse transaction date from various string formats."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value

    cleaned = value.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"

    try:
        return datetime.fromisoformat(cleaned)
    except ValueError:
        pass

    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            return datetime.strptime(cleaned, fmt)
        except ValueError:
            continue

    raise DataValidationError(
        message=f"Unable to parse transaction_date: {value}",
        errors=[{"field": "transaction_date", "value": value}],
    )
