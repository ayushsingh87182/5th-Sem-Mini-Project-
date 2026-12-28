#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND="$ROOT/project_aether_backend"
FRONTEND="$ROOT/project_aether_frontend"
BACKEND_VENV="$ROOT/.venv-backend"
FRONTEND_VENV="$ROOT/.venv-frontend"

python3 -m venv "$BACKEND_VENV"
python3 -m venv "$FRONTEND_VENV"
"$BACKEND_VENV/bin/pip" install -r "$BACKEND/requirements.txt"
"$FRONTEND_VENV/bin/pip" install -r "$FRONTEND/requirements.txt"

export AETHER_DATABASE_URL="sqlite:///$BACKEND/aether.db"
(
  cd "$BACKEND"
  "$BACKEND_VENV/bin/uvicorn" main:app --host 127.0.0.1 --port 8000
) &
API_PID=$!
sleep 3
(
  cd "$FRONTEND"
  MOCK_MODE=false AETHER_API_URL=http://127.0.0.1:8000 REFRESH_SECONDS=3 \
    "$FRONTEND_VENV/bin/streamlit" run app.py --server.address 127.0.0.1 --server.port 8501
) &
UI_PID=$!
sleep 3
(
  cd "$ROOT"
  "$BACKEND_VENV/bin/python" integration/run_dynamic_demo.py \
    --interval-seconds 5 --fault-every-seconds 60 --fault-duration-seconds 25
) &
SIM_PID=$!

cleanup() {
  kill "$SIM_PID" "$UI_PID" "$API_PID" 2>/dev/null || true
}
trap cleanup EXIT INT TERM
echo "Dashboard: http://127.0.0.1:8501 | API docs: http://127.0.0.1:8000/docs"
wait
