# 2026-12-14 · Recovery from an empty remote
The previous machine had unpublished files. Rebuilt the local journey in the new checkout. Moved API from reserved port 8000 to 8100. Replaced the polling plus Redis setup with conditional SQL claims. See docs/adr/0001-architecture.md for tradeoffs.

Executed npm run build in apps/web, strict TypeScript passed. Ran .venv/bin/python -m pytest -q against SQLite and again with a fresh local PostgreSQL 16 test database. Each run passed 13 tests. Ran node apps/web/smoke.mjs against the local SQLite preview. Desktop and mobile checks, signup, forecast, export, simulation, lookup, import and reload passed. No hosted CI result claimed. Provider access still requires configuration.

Next exercise. Compare the selected model on untouched orders. Add deploy-time migration tests, independent throttling and authenticated provider checks.

## 2026-12-14 · UI release from 630fce1
In analytics_core.summary, group order IDs and buyers by UTC date before drawing daily traces. Distinct monthly buyers cannot be inferred by summing daily counts. Ek buyer do din aaye toh daily count dono din badhega, monthly sirf ek baar. The dashboard now links to the outlook and the forecast panel compares MAE using bars, with exact values in text. Verify by hand with one receipt containing two items. npm run build passed. pytest passed 14 tests on SQLite and the same 14 on PostgreSQL 16. node apps/web/smoke.mjs passed on desktop and mobile widths. These are local results.

## 2026-12-14 · Public verification
Render served release 11b1225 with PostgreSQL. GitHub Actions run 49268324853 checked the public homepage, database readiness, synthetic metrics, forecast with 16.57% WAPE, scenario, analyst, CSV download, mobile navigation, withheld churn, CSV replacement, persistence after reload and sign-out. Account creation ran locally only. A browser request for favicon.ico returned 404. The site has no custom tab icon. Vercel user lookup worked but project creation and direct deployment returned 403. The free PostgreSQL database expires January 13, 2027. Migrate before expiry to preserve data.
