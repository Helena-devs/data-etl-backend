from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, field_validator


class TransactionPayload(BaseModel):
    """Expected structure for a single transaction record."""

    transaction_id: str = Field(..., min_length=1, max_length=100)
    customer_id: str = Field(..., min_length=1, max_length=100)
    amount: float = Field(..., gt=0)
    currency: str = Field(default="USD", min_length=3, max_length=3)
    category: str | None = Field(default=None, max_length=100)
    transaction_date: datetime | str | None = None
    status: str = Field(default="completed", max_length=50)
    metadata: dict[str, Any] | None = None

    @field_validator("currency")
    @classmethod
    def uppercase_currency(cls, value: str) -> str:
        return value.upper()

    @field_validator("amount")
    @classmethod
    def round_amount(cls, value: float) -> float:
        return round(value, 2)


class IngestRecord(BaseModel):
    external_id: str | None = Field(default=None, max_length=255)
    payload: dict[str, Any]


class IngestRequest(BaseModel):
    source: str = Field(..., min_length=1, max_length=100, examples=["api", "partner_sync"])
    records: list[IngestRecord] = Field(..., min_length=1, max_length=1000)


class IngestResponse(BaseModel):
    batch_id: int
    source: str
    total_records: int
    processed_records: int
    failed_records: int
    status: str
    message: str
