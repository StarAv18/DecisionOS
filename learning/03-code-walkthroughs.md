# Trace these calls
1. apps/web/app/page.tsx Home → refresh. A fresh tab without a cookie requests a synthetic session.
2. api.py current checks Space.token against digest(cookie). The database stores a digest of a high-entropy token. Login uses scrypt for human passwords.
3. analytics_core.py parse computes q * p - d. Preview validates without saving. Summary counts distinct receipts, so two products on one receipt still yield one order.
4. api.py work claims a job, commits before CPU work, then rechecks Space.version and Space.lease. An import increments the version, preventing stale publication.
5. analytics_core.py forecast calls candidates(y[:i]). For i=30 the last available index is 29, and the three matching weekdays are indices 23, 16 and 9.
6. API scenario and answer compute values server-side. Only exact supported questions are evaluated.

## 2026-12-16 · Analytics and Power BI

analytics_core.parse keeps cents at row[5] when category is appended. bi_analytics.analyze uses `orders.add(order)` to avoid double counting. The embed identity comes from Space.id and Space.version. A fresh upload changes the key so a stale import cannot match new tokens.

## 2026-12-16 · Retention and on-device analyst

Follow analytics_core.churn from cohort(120) through cross_val_score, cohort(60) evaluation and cohort(0) scoring. Read analyst.query for the selected window. The UI uses a separate worker for open questions. Its stop function terminates the worker on exit.
