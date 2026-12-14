#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")"
export OMP_NUM_THREADS=1
.venv/bin/python -m uvicorn api:app --port 8100 &
api=$!
(cd apps/web && exec node node_modules/next/dist/bin/next start -H 0.0.0.0 -p 3000) &
web=$!
trap 'kill "$api" "$web" 2>/dev/null || true' EXIT
wait -n
