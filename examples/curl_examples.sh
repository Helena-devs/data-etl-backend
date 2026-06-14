#!/usr/bin/env bash
# Example API requests for the Data ETL Backend
# Usage: bash examples/curl_examples.sh
# Note: Change BASE_URL if port 8000 is already in use (e.g. http://localhost:8080)

BASE_URL="${BASE_URL:-http://localhost:8000}"

echo "=== Health Check ==="
curl -s "${BASE_URL}/health" | python -m json.tool

echo -e "\n=== Ingest Batch Data ==="
curl -s -X POST "${BASE_URL}/api/v1/ingest" \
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
  }' | python -m json.tool

echo -e "\n=== Get Processed Data ==="
curl -s "${BASE_URL}/api/v1/data?page=1&page_size=10" | python -m json.tool

echo -e "\n=== Filter by Customer ==="
curl -s "${BASE_URL}/api/v1/data?customer_id=CUST-42" | python -m json.tool

echo -e "\n=== Analytics: Total by Category ==="
curl -s "${BASE_URL}/api/v1/analytics?query_type=total_by_category" | python -m json.tool

echo -e "\n=== Analytics: Daily Summary ==="
curl -s "${BASE_URL}/api/v1/analytics?query_type=daily_summary&limit=30" | python -m json.tool

echo -e "\n=== Analytics: Top Customers ==="
curl -s "${BASE_URL}/api/v1/analytics?query_type=top_customers&limit=5" | python -m json.tool

echo -e "\n=== Retry Failed Record (example) ==="
curl -s -X POST "${BASE_URL}/api/v1/ingest/retry/1" | python -m json.tool
