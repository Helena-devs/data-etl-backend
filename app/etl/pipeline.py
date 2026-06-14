from typing import Any

from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.db.models import (
    ETLLog,
    IngestionBatch,
    IngestionStatus,
    ProcessedTransaction,
    RawDataRecord,
    RawRecordStatus,
)
from app.etl.retry import with_retry
from app.etl.transformers import transform_to_processed
from app.etl.validators import DataValidationError, validate_transaction_payload

logger = get_logger(__name__)


class ETLPipeline:
    """Orchestrates validation, transformation, and persistence of raw records."""

    def __init__(self, db: Session):
        self.db = db

    def process_batch(self, batch: IngestionBatch) -> IngestionBatch:
        """Process all raw records in a batch."""
        batch.status = IngestionStatus.PROCESSING
        self.db.commit()

        self._log(
            stage="batch_start",
            message=f"Starting ETL for batch {batch.id}",
            batch_id=batch.id,
        )

        raw_records = (
            self.db.query(RawDataRecord)
            .filter(RawDataRecord.batch_id == batch.id)
            .order_by(RawDataRecord.id)
            .all()
        )

        processed = 0
        failed = 0

        for record in raw_records:
            success = self.process_record(record, batch_id=batch.id)
            if success:
                processed += 1
            else:
                failed += 1

        batch.processed_records = processed
        batch.failed_records = failed

        if failed == 0:
            batch.status = IngestionStatus.COMPLETED
        elif processed == 0:
            batch.status = IngestionStatus.FAILED
        else:
            batch.status = IngestionStatus.PARTIAL

        self.db.commit()

        self._log(
            stage="batch_complete",
            message=f"Batch {batch.id} complete: {processed} processed, {failed} failed",
            batch_id=batch.id,
            details={"processed": processed, "failed": failed, "status": batch.status.value},
        )

        logger.info(
            "Batch %s finished with status=%s (processed=%s, failed=%s)",
            batch.id,
            batch.status.value,
            processed,
            failed,
        )

        return batch

    def process_record(self, record: RawDataRecord, batch_id: int | None = None) -> bool:
        """Process a single raw record through the ETL pipeline."""
        try:
            validated = validate_transaction_payload(record.payload)
            record.status = RawRecordStatus.VALIDATED
            self.db.flush()

            self._log(
                stage="validation",
                message=f"Record {record.id} validated successfully",
                raw_data_id=record.id,
                batch_id=batch_id,
            )

            processed = transform_to_processed(validated, raw_data_id=record.id)

            @with_retry()
            def _persist() -> None:
                self.db.add(processed)
                self.db.flush()

            _persist()

            record.status = RawRecordStatus.TRANSFORMED
            record.error_message = None
            self.db.commit()

            self._log(
                stage="transformation",
                message=f"Record {record.id} transformed to transaction {processed.transaction_id}",
                raw_data_id=record.id,
                batch_id=batch_id,
                details={"transaction_id": processed.transaction_id},
            )

            return True

        except DataValidationError as exc:
            return self._handle_failure(
                record,
                stage="validation",
                error=str(exc),
                details={"errors": exc.errors},
                batch_id=batch_id,
            )
        except Exception as exc:
            self.db.rollback()
            return self._handle_failure(
                record,
                stage="transformation",
                error=str(exc),
                batch_id=batch_id,
            )

    def _handle_failure(
        self,
        record: RawDataRecord,
        stage: str,
        error: str,
        batch_id: int | None = None,
        details: dict[str, Any] | None = None,
    ) -> bool:
        record.retry_count += 1
        record.status = RawRecordStatus.FAILED
        record.error_message = error
        self.db.commit()

        self._log(
            stage=stage,
            message=f"Record {record.id} failed: {error}",
            raw_data_id=record.id,
            batch_id=batch_id,
            level="ERROR",
            details=details,
        )

        logger.error("ETL failed for record %s at stage %s: %s", record.id, stage, error)
        return False

    def _log(
        self,
        stage: str,
        message: str,
        raw_data_id: int | None = None,
        batch_id: int | None = None,
        level: str = "INFO",
        details: dict[str, Any] | None = None,
    ) -> None:
        log_entry = ETLLog(
            raw_data_id=raw_data_id,
            batch_id=batch_id,
            level=level,
            stage=stage,
            message=message,
            details=details,
        )
        self.db.add(log_entry)
        self.db.flush()

    def retry_failed_record(self, record_id: int) -> bool:
        """Retry processing a previously failed record."""
        record = self.db.query(RawDataRecord).filter(RawDataRecord.id == record_id).first()
        if not record:
            raise ValueError(f"Raw record {record_id} not found")
        if record.status != RawRecordStatus.FAILED:
            raise ValueError(f"Record {record_id} is not in failed status")

        existing = (
            self.db.query(ProcessedTransaction)
            .filter(ProcessedTransaction.raw_data_id == record.id)
            .first()
        )
        if existing:
            self.db.delete(existing)
            self.db.flush()

        record.status = RawRecordStatus.RECEIVED
        record.error_message = None
        self.db.commit()

        return self.process_record(record, batch_id=record.batch_id)
