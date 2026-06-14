from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.analytics import AnalyticsQueryRequest, AnalyticsResponse
from app.services.analytics_service import AnalyticsService

router = APIRouter()

QueryType = Literal[
    "total_by_category",
    "total_by_customer",
    "daily_summary",
    "status_breakdown",
    "top_customers",
]


def parse_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Invalid date format: {value}. Use ISO 8601.",
        ) from exc


def get_analytics_request(
    query_type: QueryType = Query(..., description="Analytics query type"),
    start_date: str | None = Query(default=None, description="ISO 8601 start date"),
    end_date: str | None = Query(default=None, description="ISO 8601 end date"),
    category: str | None = Query(default=None),
    customer_id: str | None = Query(default=None),
    limit: int = Query(default=10, ge=1, le=100),
) -> AnalyticsQueryRequest:
    return AnalyticsQueryRequest(
        query_type=query_type,
        start_date=parse_date(start_date),
        end_date=parse_date(end_date),
        category=category,
        customer_id=customer_id,
        limit=limit,
    )


@router.get("/analytics", response_model=AnalyticsResponse)
def run_analytics(
    request: AnalyticsQueryRequest = Depends(get_analytics_request),
    db: Session = Depends(get_db),
) -> AnalyticsResponse:
    """
    Execute predefined SQL analytics queries.

    Available query types:
    - `total_by_category` — aggregate amounts by category
    - `total_by_customer` — aggregate amounts by customer
    - `daily_summary` — daily transaction summaries
    - `status_breakdown` — counts by transaction status
    - `top_customers` — highest-spending customers
    """
    service = AnalyticsService(db)
    return service.run_query(request)
