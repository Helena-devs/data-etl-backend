-- Data Processing & ETL Backend System
-- PostgreSQL initialization script

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Enums
DO $$ BEGIN
    CREATE TYPE ingestion_status AS ENUM ('pending', 'processing', 'completed', 'failed', 'partial');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

DO $$ BEGIN
    CREATE TYPE raw_record_status AS ENUM ('received', 'validated', 'transformed', 'failed');
EXCEPTION
    WHEN duplicate_object THEN NULL;
END $$;

-- Ingestion batches
CREATE TABLE IF NOT EXISTS ingestion_batches (
    id SERIAL PRIMARY KEY,
    source VARCHAR(100) NOT NULL,
    total_records INTEGER DEFAULT 0,
    processed_records INTEGER DEFAULT 0,
    failed_records INTEGER DEFAULT 0,
    status ingestion_status DEFAULT 'pending',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_ingestion_batches_source ON ingestion_batches (source);
CREATE INDEX IF NOT EXISTS ix_ingestion_batches_status ON ingestion_batches (status);

-- Raw data
CREATE TABLE IF NOT EXISTS raw_data (
    id SERIAL PRIMARY KEY,
    batch_id INTEGER REFERENCES ingestion_batches(id) ON DELETE SET NULL,
    source VARCHAR(100) NOT NULL,
    external_id VARCHAR(255),
    payload JSONB NOT NULL,
    status raw_record_status DEFAULT 'received',
    error_message TEXT,
    retry_count INTEGER DEFAULT 0,
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_raw_data_batch_id ON raw_data (batch_id);
CREATE INDEX IF NOT EXISTS ix_raw_data_source ON raw_data (source);
CREATE INDEX IF NOT EXISTS ix_raw_data_external_id ON raw_data (external_id);
CREATE INDEX IF NOT EXISTS ix_raw_data_status ON raw_data (status);
CREATE INDEX IF NOT EXISTS ix_raw_data_payload_gin ON raw_data USING GIN (payload);

-- Processed transactions
CREATE TABLE IF NOT EXISTS processed_transactions (
    id SERIAL PRIMARY KEY,
    raw_data_id INTEGER UNIQUE NOT NULL REFERENCES raw_data(id) ON DELETE CASCADE,
    customer_id VARCHAR(100) NOT NULL,
    transaction_id VARCHAR(100) NOT NULL UNIQUE,
    amount NUMERIC(12, 2) NOT NULL,
    currency VARCHAR(3) DEFAULT 'USD',
    category VARCHAR(100),
    transaction_date TIMESTAMPTZ,
    status VARCHAR(50) DEFAULT 'completed',
    metadata JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_processed_transactions_raw_data_id ON processed_transactions (raw_data_id);
CREATE INDEX IF NOT EXISTS ix_processed_transactions_customer_id ON processed_transactions (customer_id);
CREATE INDEX IF NOT EXISTS ix_processed_transactions_category ON processed_transactions (category);
CREATE INDEX IF NOT EXISTS ix_processed_transactions_status ON processed_transactions (status);

-- ETL logs
CREATE TABLE IF NOT EXISTS etl_logs (
    id SERIAL PRIMARY KEY,
    raw_data_id INTEGER REFERENCES raw_data(id) ON DELETE SET NULL,
    batch_id INTEGER REFERENCES ingestion_batches(id) ON DELETE SET NULL,
    level VARCHAR(20) DEFAULT 'INFO',
    stage VARCHAR(50) NOT NULL,
    message TEXT NOT NULL,
    details JSONB,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_etl_logs_raw_data_id ON etl_logs (raw_data_id);
CREATE INDEX IF NOT EXISTS ix_etl_logs_batch_id ON etl_logs (batch_id);
CREATE INDEX IF NOT EXISTS ix_etl_logs_stage ON etl_logs (stage);
