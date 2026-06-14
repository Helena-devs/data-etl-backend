from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ProcessedDataResponse(BaseModel):
    id: int
    raw_data_id: int
    customer_id: str
    transaction_id: str
    amount: float
    currency: str
    category: str | None
    transaction_date: datetime | None
    status: str
    metadata: dict[str, Any] | None = Field(default=None, validation_alias="metadata_")
    created_at: datetime

    model_config = {"from_attributes": True}


class DataListResponse(BaseModel):
    total: int
    page: int
    page_size: int
    items: list[ProcessedDataResponse]
