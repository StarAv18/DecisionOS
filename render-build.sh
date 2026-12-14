#!/usr/bin/env bash
set -euo pipefail
python -m pip install -r requirements.txt
cd apps/web
npm ci --no-audit --no-fund
STATIC_DASHBOARD=1 npm run build
test -s out/index.html
