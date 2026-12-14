# 2026-12-14 · Recovery from an empty remote
The previous machine had unpublished files. Rebuilt the local journey in the new checkout. Moved API from reserved port 8000 to 8100. Replaced the polling plus Redis setup with conditional SQL claims. See docs/adr/0001-architecture.md for tradeoffs.

Executed npm run build in apps/web, strict TypeScript passed. Ran .venv/bin/python -m pytest -q against SQLite and again with a fresh local PostgreSQL 16 test database. Each run passed 13 tests. Ran node apps/web/smoke.mjs against the local SQLite preview. Desktop and mobile checks, signup, forecast, export, simulation, lookup, import and reload passed. No hosted CI result claimed. Provider access still requires configuration.

Next exercise. Compare the selected model on untouched orders. Add deploy-time migration tests, independent throttling and authenticated provider checks.
