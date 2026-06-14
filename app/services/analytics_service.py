from datetime import datetime, timezone
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas.analytics import AnalyticsQueryRequest, AnalyticsResponse, AnalyticsRow


class AnalyticsService:
    """
    Executes predefined SQL analytics queries.

    Uses parameterized queries to prevent SQL injection.
    """

    QUERY_TEMPLATES: dict[str, str] = {
        "total_by_category": """
            SELECT
                category,
                COUNT(*) AS transaction_count,
                SUM(amount) AS total_amount,
                AVG(amount) AS avg_amount
            FROM processed_transactions
            WHERE (:category IS NULL OR category = :category)
              AND (:start_date IS NULL OR transaction_date >= :start_date)
              AND (:end_date IS NULL OR transaction_date <= :end_date)
            GROUP BY category
            ORDER BY total_amount DESC
            LIMIT :limit
        """,
        "total_by_customer": """
            SELECT
                customer_id,
                COUNT(*) AS transaction_count,
                SUM(amount) AS total_amount,
                AVG(amount) AS avg_amount
            FROM processed_transactions
            WHERE (:customer_id IS NULL OR customer_id = :customer_id)
              AND (:start_date IS NULL OR transaction_date >= :start_date)
              AND (:end_date IS NULL OR transaction_date <= :end_date)
            GROUP BY customer_id
            ORDER BY total_amount DESC
            LIMIT :limit
        """,
        "daily_summary": """
            SELECT
                DATE(transaction_date) AS transaction_day,
                COUNT(*) AS transaction_count,
                SUM(amount) AS total_amount,
                COUNT(DISTINCT customer_id) AS unique_customers
            FROM processed_transactions
            WHERE (:start_date IS NULL OR transaction_date >= :start_date)
              AND (:end_date IS NULL OR transaction_date <= :end_date)
            GROUP BY DATE(transaction_date)
            ORDER BY transaction_day DESC
            LIMIT :limit
        """,
        "status_breakdown": """
            SELECT
                status,
                COUNT(*) AS transaction_count,
                SUM(amount) AS total_amount
            FROM processed_transactions
            WHERE (:start_date IS NULL OR transaction_date >= :start_date)
              AND (:end_date IS NULL OR transaction_date <= :end_date)
            GROUP BY status
            ORDER BY transaction_count DESC
        """,
        "top_customers": """
            SELECT
                customer_id,
                COUNT(*) AS transaction_count,
                SUM(amount) AS total_amount,
                MAX(transaction_date) AS last_transaction
            FROM processed_transactions
            WHERE (:start_date IS NULL OR transaction_date >= :start_date)
              AND (:end_date IS NULL OR transaction_date <= :end_date)
            GROUP BY customer_id
            ORDER BY total_amount DESC
            LIMIT :limit
        """,
    }

    DIMENSION_KEYS: dict[str, list[str]] = {
        "total_by_category": ["category"],
        "total_by_customer": ["customer_id"],
        "daily_summary": ["transaction_day"],
        "status_breakdown": ["status"],
        "top_customers": ["customer_id", "last_transaction"],
    }

    METRIC_KEYS: dict[str, list[str]] = {
        "total_by_category": ["transaction_count", "total_amount", "avg_amount"],
        "total_by_customer": ["transaction_count", "total_amount", "avg_amount"],
        "daily_summary": ["transaction_count", "total_amount", "unique_customers"],
        "status_breakdown": ["transaction_count", "total_amount"],
        "top_customers": ["transaction_count", "total_amount"],
    }

    def __init__(self, db: Session):
        self.db = db

    def run_query(self, request: AnalyticsQueryRequest) -> AnalyticsResponse:
        sql = self.QUERY_TEMPLATES[request.query_type]
        params = {
            "start_date": request.start_date,
            "end_date": request.end_date,
            "category": request.category.lower() if request.category else None,
            "customer_id": request.customer_id,
            "limit": request.limit,
        }

        result = self.db.execute(text(sql), params)
        rows = [dict(row._mapping) for row in result]

        formatted = [
            self._format_row(request.query_type, row) for row in rows
        ]

        return AnalyticsResponse(
            query_type=request.query_type,
            total_rows=len(formatted),
            results=formatted,
            executed_at=datetime.now(timezone.utc),
        )

    def _format_row(self, query_type: str, row: dict[str, Any]) -> AnalyticsRow:
        dimensions = {
            key: self._serialize_value(row[key])
            for key in self.DIMENSION_KEYS[query_type]
            if key in row
        }
        metrics = {
            key: self._serialize_value(row[key])
            for key in self.METRIC_KEYS[query_type]
            if key in row
        }
        return AnalyticsRow(dimensions=dimensions, metrics=metrics)

    @staticmethod
    def _serialize_value(value: Any) -> Any:
        if hasattr(value, "isoformat"):
            return value.isoformat()
        if value is not None and hasattr(value, "__float__"):
            return float(value)
        return value
