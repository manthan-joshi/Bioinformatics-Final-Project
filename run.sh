#!/bin/bash
# Convenience script: seed the DB, start the API, then start the dashboard.
# Ctrl+C stops both.

set -e

cd "$(dirname "$0")"

echo "==> Seeding database..."
python -m app.seed

echo ""
echo "==> Starting Taxonomer"
echo "    API:        http://localhost:8000  (docs at /docs)"
echo "    Dashboard:  http://localhost:8050"
echo ""

# Start FastAPI in the background
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload &
API_PID=$!

# Make sure the API gets killed when this script exits
trap "echo '' ; echo '==> Shutting down API (pid $API_PID)...' ; kill $API_PID 2>/dev/null || true" EXIT

# Give FastAPI a moment to boot before the dashboard starts hitting it
sleep 2

# Dashboard runs in the foreground
python dashboard/app.py
