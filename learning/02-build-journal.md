# 2026-12-14 · Recovery from an empty remote
The previous machine had unpublished files. Rebuilt the local journey in the new checkout. Moved API from reserved port 8000 to 8100. Replaced the polling plus Redis setup with conditional SQL claims. See docs/adr/0001-architecture.md for tradeoffs.

Executed npm run build in apps/web, strict TypeScript passed. Ran .venv/bin/python -m pytest -q against SQLite and again with a fresh local PostgreSQL 16 test database. Each run passed 13 tests. Ran node apps/web/smoke.mjs against the local SQLite preview. Desktop and mobile checks, signup, forecast, export, simulation, lookup, import and reload passed. No hosted CI result claimed. Provider access still requires configuration.

Next exercise. Compare the selected model on untouched orders. Add deploy-time migration tests, independent throttling and authenticated provider checks.

## 2026-12-14 · UI release from 630fce1
In analytics_core.summary, group order IDs and buyers by UTC date before drawing daily traces. Distinct monthly buyers cannot be inferred by summing daily counts. Ek buyer do din aaye toh daily count dono din badhega, monthly sirf ek baar. The dashboard now links to the outlook and the forecast panel compares MAE using bars, with exact values in text. Verify by hand with one receipt containing two items. npm run build passed. pytest passed 14 tests on SQLite and the same 14 on PostgreSQL 16. node apps/web/smoke.mjs passed on desktop and mobile widths. These are local results.

## 2026-12-14 · Public verification
Render served release 11b1225 with PostgreSQL. GitHub Actions run 49268324853 checked the public homepage, database readiness, synthetic metrics, forecast with 16.57% WAPE, scenario, analyst, CSV download, mobile navigation, withheld churn, CSV replacement, persistence after reload and sign-out. Account creation ran locally only. A browser request for favicon.ico returned 404. The site has no custom tab icon. Vercel user lookup worked but project creation and direct deployment returned 403. The free PostgreSQL database expires January 13, 2027. Migrate before expiry to preserve data.

## 2026-12-14 · Neon preparation from cd7e2af
The cloud OAuth callback targets loopback on the cloud computer. Browser approval from a separate device requires a supported handoff. Never put a callback URL, connection string or API key in chat. neon_check.py uses the Neon HTTPS API to verify organization, project, branch and a single read-write endpoint. The live check still needs the secure key. The five mock checks in test_neon_check.py test filtering and mismatches, not live access.

Run .venv/bin/python -m pytest -q (19 passed locally). With local Compose PostgreSQL on 127.0.0.1 and its local POSTGRES_PASSWORD exported, run .venv/bin/python migration_rehearsal.py. It creates two disposable local databases, leaves them for inspection, and rehearses copying 12 synthetic records twice. No production connection is used by the local runner. A read-only repeatable snapshot keeps the source stable. Destination DDL and inserts are rolled back after full row comparisons. Active jobs and pre-existing tables fail closed. Session tokens are cleared. Rollback ka matlab hai ki test ke changes save nahi hote.

Before a real transfer, verify branch ownership and expiry, back up and restore-test the source, pause writes, drain jobs, use a direct TLS connection, verify all records and test the destination before switching traffic. Keep the source intact. This rehearsal has no cutover or commit mode.

## 2026-12-14 · Cutover preparation from 0e388ff
Verified the intended Neon organization, project and branch through the management API. The branch reported no expiration and the target database had zero public tables. Added a maintenance switch in api.guard and an explicitly configured startup transfer in migration_rehearsal.py. Transfer first rehearses with rollback, then commits and marks a verified target. The old DB is read only during copying. Existing session cookies expire. The worker sleeps between jobs to avoid spending compute on empty queue polls.

On disposable PostgreSQL 16, verified 12 synthetic records, rollback, active job rejection, a committed transfer, session invalidation and idempotent restart. Both SQLite and PostgreSQL passed 20 tests each. The local browser test passed against the combined dashboard on port 8160. Production verification is a separate step.

## 2026-12-14 · Neon live at 178e738
Verified the MCP branch lookup using the secure key. Paused POST requests and confirmed maintenance twice. Render verified one workspace during transfer. Immediately after copying, the Neon table contained one row, zero active tokens and the completion marker. Temporary anonymous sessions expire and can be removed on the next demo login. A scenario saved through the public API was read back and matched a direct Neon aggregate. The hosted browser passed desktop and mobile checks. The old credential was removed, Render restarted, and both health endpoints passed. The original Render database is retained separately pending its scheduled expiration. Free usage limits still apply.

## 2026-12-16 · Analytics and Power BI

Base 1777f79. Find the integration SHA with `git log -1 --format=%H -- powerbi/views.sql`. Goal was to reconcile sales and protect private reports. Import reduces query load at the cost of refresh lag. Local SQLite had 27 passes and one PostgreSQL skip. PostgreSQL had 28 passes. Both browser builds passed. Live Microsoft validation remains pending.

## 2026-12-16 · Power BI Desktop project

Base ff36288. Find the project commit with `git log -1 --format=%H -- powerbi/DecisionOS.pbip`. The earlier setup recipes required manual report assembly. The new PBIP points at DecisionOS.Report/definition.pbir, which resolves ../DecisionOS.SemanticModel. The four-page report uses an offline synthetic snapshot. This makes the demo portable but requires a separate refresh path for current orders.

PBIP ek entry file hai. Visuals Report folder mein hain aur measures model.bim mein. Sirf entry file download karoge toh report nahi khulegi. If charts show no data, refresh the model and check View as. If a visual breaks after renaming a measure, compare its Property with the model name. The validator also had to resolve Microsoft's embedded schema by download URL because its internal ID had different punctuation.

Run `python -m pytest -q test_powerbi_project.py`. The tests decode the synthetic rows, compare forecast history and check visual bindings. PostgreSQL suite passed 30 tests. Windows rendering and Microsoft Service access are unverified.

Concept questions. Why use a project? Why exclude the cache? When does a snapshot become stale? Why exclude refunds? Why is growth sometimes blank?

Implementation questions. Where is byPath? How does Binary.Decompress restore rows? Which field identifies an order? What does WorkspaceReader filter? How does the test detect overlapping rectangles?

Practice and teach-back, pending personal verification. Open the project, refresh and explain how a slicer changes Revenue. Reproduce $59,446.67 for the last 30 observed days. Explain how Desktop author access differs from the embedded user role.

## 2026-12-16 · Retention and on-device analyst

Base b5d5bc4. Locate this phase with git log -1 --format=%H -- analyst.py. Goal was useful rankings without lowering the gate and an analyst without paid inference. Local CPU inference saves server resources but depends on the device. SQLite had 31 passes plus the PostgreSQL-only skip. PostgreSQL passed 32 tests.

Browser verification. With WebGPU unavailable, Chromium loaded the CPU model and generated $81.30 for a request for average order value. This matched the 30-day dashboard. One correct response does not establish general answer quality.
