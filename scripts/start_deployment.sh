#!/usr/bin/env bash
set -euo pipefail

echo "=== EcoTravel Advisor: starting Rasa ==="
rasa run \
  --enable-api \
  --cors "*" \
  --port 5005 \
  --credentials credentials.yml \
  --endpoints endpoints.yml \
  > /tmp/rasa.log 2>&1 &
RASA_PID=$!

echo "=== EcoTravel Advisor: starting FastAPI ==="
uvicorn api.main:app --host 127.0.0.1 --port 8000 > /tmp/fastapi.log 2>&1 &
API_PID=$!

cleanup() {
  echo "=== EcoTravel Advisor: shutting down ==="
  kill "$RASA_PID" "$API_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "=== Waiting for internal services ==="
for i in $(seq 1 90); do
  if curl -fsS http://127.0.0.1:8000/health >/dev/null 2>&1 && \
     curl -fsS http://127.0.0.1:5005/version >/dev/null 2>&1; then
    echo "=== Internal services are ready ==="
    break
  fi

  if ! kill -0 "$RASA_PID" 2>/dev/null; then
    echo "Rasa stopped during startup."
    cat /tmp/rasa.log
    exit 1
  fi

  if ! kill -0 "$API_PID" 2>/dev/null; then
    echo "FastAPI stopped during startup."
    cat /tmp/fastapi.log
    exit 1
  fi

  sleep 2

  if [ "$i" -eq 90 ]; then
    echo "Timed out waiting for Rasa/FastAPI."
    echo "--- Rasa log ---"
    cat /tmp/rasa.log
    echo "--- FastAPI log ---"
    cat /tmp/fastapi.log
    exit 1
  fi
done

echo "=== Starting Streamlit on Render's public port ==="
exec streamlit run streamlit_app.py --server.address=0.0.0.0 --server.port="${PORT:-8501}" --server.headless=true
