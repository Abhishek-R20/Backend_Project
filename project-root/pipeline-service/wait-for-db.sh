#!/bin/sh
# wait-for-db.sh — waits until PostgreSQL is actually accepting connections
# Usage: ./wait-for-db.sh && uvicorn main:app ...

set -e

HOST="${DB_HOST:-postgres}"
PORT="${DB_PORT:-5432}"
MAX_RETRIES=30
RETRY_INTERVAL=2

echo "⏳ Waiting for PostgreSQL at $HOST:$PORT..."

i=0
while ! nc -z "$HOST" "$PORT" 2>/dev/null; do
    i=$((i + 1))
    if [ "$i" -ge "$MAX_RETRIES" ]; then
        echo "❌ PostgreSQL did not become ready in time. Exiting."
        exit 1
    fi
    echo "   Attempt $i/$MAX_RETRIES — retrying in ${RETRY_INTERVAL}s..."
    sleep "$RETRY_INTERVAL"
done

echo "✅ PostgreSQL is ready! Starting FastAPI..."
exec "$@"
