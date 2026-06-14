# Data Processing & ETL Backend System

Production-ready ETL backend system built with FastAPI, PostgreSQL, and Docker. Ingests structured and semi-structured JSON data, validates and transforms it through an ETL pipeline, stores results in normalized tables, and exposes SQL-based analytics endpoints.

## Demo

![elt-demo](./assets/elt-demo.gif)

## Features

- **Data Ingestion** — REST API for single and batch JSON ingestion
- **ETL Pipeline** — Validation, transformation, and persistence with audit logging
- **Normalized Schema** — Separate `raw_data` and `processed_transactions` tables
- **SQL Analytics** — Predefined, parameterized analytics queries (filtering & aggregation)
- **Retry Mechanism** — Configurable retry for transient failures + manual retry endpoint
- **Docker Ready** — Full `docker-compose` setup with PostgreSQL + API service

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐     ┌──────────────┐
│  API Layer  │────▶│   Services   │────▶│  ETL Layer  │────▶│  PostgreSQL  │
│  (FastAPI)  │     │  (Business)  │     │ (Pipeline)  │     │   (Storage)  │
└─────────────┘     └──────────────┘     └─────────────┘     └──────────────┘
       │                    │                    │
       ▼                    ▼                    ▼
  /ingest              IngestionService      Validators
  /data                DataService           Transformers
  /analytics           AnalyticsService      Retry + Logging
```

## Project Structure

```
data-etl-backend/
├── app/
│   ├── api/                  # FastAPI routes
│   │   ├── routes/
│   │   │   ├── ingest.py     # POST /ingest
│   │   │   ├── data.py       # GET /data
│   │   │   └── analytics.py  # GET /analytics
│   │   └── router.py
│   ├── core/                 # Logging, shared utilities
│   ├── db/                   # SQLAlchemy models & database
│   ├── etl/                  # ETL pipeline (validate, transform, retry)
│   ├── schemas/              # Pydantic request/response models
│   ├── services/             # Business logic layer
│   ├── config.py
│   └── main.py
├── sql/
│   └── init.sql              # PostgreSQL schema initialization
├── docker-compose.yml
├── Dockerfile
├── requirements.txt
└── README.md
```

## Quick Start

### Prerequisites

- [Docker](https://www.docker.com/) & Docker Compose
- (Optional) Python 3.12+ for local development

### Run with Docker

```bash
# Clone and start services
git clone <your-repo-url>
cd data-etl-backend

docker compose up --build
```

The API will be available at:

- **API**: [http://localhost:8002](http://localhost:8000)
- **Swagger Docs**: [http://localhost:8002/docs](http://localhost:8000/docs)
- **Health Check**: [http://localhost:8002/health](http://localhost:8000/health)

### Local Development (without Docker)

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

pip install -r requirements.txt
cp .env.example .env

# Start PostgreSQL (or use docker compose up db)
uvicorn app.main:app --reload --port 8000
```

## API Endpoints


| Method | Endpoint                           | Description                            |
| ------ | ---------------------------------- | -------------------------------------- |
| `POST` | `/api/v1/ingest`                   | Ingest batch JSON data and run ETL     |
| `POST` | `/api/v1/ingest/retry/{record_id}` | Retry a failed raw record              |
| `GET`  | `/api/v1/data`                     | Retrieve processed data (with filters) |
| `GET`  | `/api/v1/data/{id}`                | Get a single processed record          |
| `GET`  | `/api/v1/analytics`                | Run SQL-based analytics queries        |
| `GET`  | `/health`                          | Service health check                   |


## Example API Requests

### 1. Ingest Batch Data

```bash
curl -X POST "http://localhost:8002/api/v1/ingest" \
  -H "Content-Type: application/json" \
  -d '{
    "source": "partner_api",
    "records": [
      {
        "external_id": "ext-001",
        "payload": {
          "transaction_id": "TXN-1001",
          "customer_id": "CUST-42",
          "amount": 149.99,
          "currency": "USD",
          "category": "Electronics",
          "transaction_date": "2025-06-01T10:30:00Z",
          "status": "completed",
          "metadata": {"channel": "web", "region": "US"}
        }
      },
      {
        "external_id": "ext-002",
        "payload": {
          "txn_id": "TXN-1002",
          "userId": "CUST-77",
          "value": 59.50,
          "type": "Groceries",
          "date": "2025-06-02",
          "metadata": {"channel": "mobile"}
        }
      }
    ]
  }'
```

**Response:**

```json
{
  "batch_id": 1,
  "source": "partner_api",
  "total_records": 2,
  "processed_records": 2,
  "failed_records": 0,
  "status": "completed",
  "message": "All 2 records processed successfully."
}
```

### 2. Retrieve Processed Data

```bash
# List all processed records (paginated)
curl "http://localhost:8002/api/v1/data?page=1&page_size=10"

# Filter by customer and category
curl "http://localhost:8002/api/v1/data?customer_id=CUST-42&category=electronics&min_amount=100"
```

### 3. Run Analytics Queries

```bash
# Total amounts by category
curl "http://localhost:8002/api/v1/analytics?query_type=total_by_category"

# Daily transaction summary
curl "http://localhost:8002/api/v1/analytics?query_type=daily_summary&start_date=2025-06-01&limit=30"

# Top customers by spend
curl "http://localhost:8002/api/v1/analytics?query_type=top_customers&limit=5"

# Status breakdown
curl "http://localhost:8002/api/v1/analytics?query_type=status_breakdown"
```

### 4. Retry Failed Record

```bash
curl -X POST "http://localhost:8002/api/v1/ingest/retry/3"
```

## Database Schema


| Table                    | Purpose                                    |
| ------------------------ | ------------------------------------------ |
| `ingestion_batches`      | Tracks batch ingestion jobs and status     |
| `raw_data`               | Stores raw JSON payloads before processing |
| `processed_transactions` | Normalized, structured transaction data    |
| `etl_logs`               | Audit trail for ETL pipeline events        |


### Entity Relationship

```
ingestion_batches (1) ──< (N) raw_data (1) ── (1) processed_transactions
                              │
                              └──< etl_logs
```

## ETL Pipeline Flow

1. **Receive** — Raw JSON stored in `raw_data` table
2. **Validate** — Pydantic schema validation with flexible field aliasing
3. **Transform** — Normalize fields (dates, categories, amounts)
4. **Persist** — Insert into `processed_transactions`
5. **Log** — Record each stage in `etl_logs`

Failed records can be retried via the `/ingest/retry/{record_id}` endpoint.

## Configuration

Environment variables (see `.env.example`):


| Variable                  | Default                                                    | Description                             |
| ------------------------- | ---------------------------------------------------------- | --------------------------------------- |
| `DATABASE_URL`            | `postgresql://etl_user:etl_password@localhost:5432/etl_db` | PostgreSQL connection                   |
| `ETL_MAX_RETRIES`         | `3`                                                        | Max retry attempts for transient errors |
| `ETL_RETRY_DELAY_SECONDS` | `2`                                                        | Base delay for exponential backoff      |
| `LOG_LEVEL`               | `INFO`                                                     | Application log level                   |
| `API_PREFIX`              | `/api/v1`                                                  | API route prefix                        |


## Tech Stack

- **Python 3.12** — Core language
- **FastAPI** — Async-ready REST API framework
- **SQLAlchemy 2.0** — ORM and database access
- **PostgreSQL 16** — Primary data store with JSONB support
- **Pydantic v2** — Data validation
- **Tenacity** — Retry mechanism
- **Docker Compose** — Container orchestration

## License

MIT