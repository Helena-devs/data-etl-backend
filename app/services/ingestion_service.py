from sqlalchemy.orm import Session

from app.db.models import IngestionBatch, IngestionStatus, RawDataRecord, RawRecordStatus
from app.etl.pipeline import ETLPipeline
from app.schemas.ingest import IngestRequest, IngestResponse


class IngestionService:
    """Handles data ingestion and triggers ETL processing."""

    def __init__(self, db: Session):
        self.db = db
        self.pipeline = ETLPipeline(db)

    def ingest_batch(self, request: IngestRequest) -> IngestResponse:
        batch = IngestionBatch(
            source=request.source,
            total_records=len(request.records),
            status=IngestionStatus.PENDING,
        )
        self.db.add(batch)
        self.db.flush()

        for item in request.records:
            raw_record = RawDataRecord(
                batch_id=batch.id,
                source=request.source,
                external_id=item.external_id,
                payload=item.payload,
                status=RawRecordStatus.RECEIVED,
            )
            self.db.add(raw_record)

        self.db.commit()
        self.db.refresh(batch)

        batch = self.pipeline.process_batch(batch)

        return IngestResponse(
            batch_id=batch.id,
            source=batch.source,
            total_records=batch.total_records,
            processed_records=batch.processed_records,
            failed_records=batch.failed_records,
            status=batch.status.value,
            message=self._build_message(batch),
        )

    def retry_failed(self, record_id: int) -> dict:
        success = self.pipeline.retry_failed_record(record_id)
        return {
            "record_id": record_id,
            "success": success,
            "message": "Record reprocessed successfully" if success else "Retry failed",
        }

    @staticmethod
    def _build_message(batch: IngestionBatch) -> str:
        if batch.status == IngestionStatus.COMPLETED:
            return f"All {batch.total_records} records processed successfully."
        if batch.status == IngestionStatus.FAILED:
            return "All records failed processing. Check ETL logs for details."
        return (
            f"Partial success: {batch.processed_records} processed, "
            f"{batch.failed_records} failed."
        )
