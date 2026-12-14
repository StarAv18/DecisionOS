set -eu
export UV_CACHE_DIR=/tmp/decision-uv npm_config_cache=/tmp/decision-npm
test -d .venv || uv venv --python 3.12
uv pip install -r requirements.txt
cd apps/web
npm ci --no-audit --no-fund
npm run build
