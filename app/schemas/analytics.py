from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class AnalyticsQueryRequest(BaseModel):
    query_type: Literal[
        "total_by_category",
        "total_by_customer",
        "daily_summary",
        "status_breakdown",
        "top_customers",
    ] = Field(..., description="Predefined analytics query type")
    start_date: datetime | None = Field(default=None, description="Filter start date (ISO 8601)")
    end_date: datetime | None = Field(default=None, description="Filter end date (ISO 8601)")
    category: str | None = Field(default=None, description="Filter by category")
    customer_id: str | None = Field(default=None, description="Filter by customer ID")
    limit: int = Field(default=10, ge=1, le=100)


class AnalyticsRow(BaseModel):
    dimensions: dict[str, Any]
    metrics: dict[str, Any]


class AnalyticsResponse(BaseModel):
    query_type: str
    total_rows: int
    results: list[AnalyticsRow]
    executed_at: datetime
