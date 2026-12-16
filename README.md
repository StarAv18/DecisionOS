# DecisionOS

**[Open the live DecisionOS demo](https://decisionos-api-32lj.onrender.com/)** · [Hosted browser verification](https://github.com/StarAv18/DecisionOS/actions/runs/49268324853)

The free Render service can take a minute to wake up. Please use synthetic data only. The app now uses Neon PostgreSQL. The active Neon branch had no scheduled expiry at migration. Free-tier usage, retention and availability limits still apply. The former Render database is no longer required.

E-commerce analytics with a private dashboard, CSV validation, next-day sales estimates, inactivity signals, scenario modeling and daily exports. Preview with synthetic data only.

![DecisionOS with synthetic orders](docs/dashboard.webp)

## Run locally
Use Node 24, Python 3.12 and uv. Run `bash install.sh` and then `bash run.sh`. Open [the local dashboard](http://localhost:3000). The initial tab starts a temporary synthetic session. Go to Settings to sign out and create a private workspace. Sessions last 24 hours. One login per account. FastAPI listens on 8100, with OpenAPI at /docs and health at /health/ready. Next proxies /api. The default database is a local SQLite file. To use PostgreSQL, set POSTGRES_PASSWORD, bring up docker compose up -d and supply the corresponding DATABASE_URL before starting. Never commit credentials.

## Analytics and private Power BI

**[Download the Power BI Desktop project](https://github.com/StarAv18/DecisionOS/archive/refs/heads/main.zip)**. Extract the ZIP, open `powerbi/DecisionOS.pbip` with its two sibling folders intact and choose Refresh. The four-page [synthetic report](powerbi/README.md) includes sales, product analytics, scenarios and forecast quality. Windows Desktop rendering remains to be verified.

[Open Analytics](https://decisionos-api-32lj.onrender.com/analytics/) for sales, product drill-down and forecast quality. FastAPI serves session-specific metrics at GET /api/v1/analytics. Use date, category and product filters or switch between daily, weekly and monthly totals. Forecasts remain workspace-wide. Rerun old forecasts to populate the rolling evaluation chart.

Try the [synthetic CSV](powerbi/example.csv) in a temporary demo. The optional category column requires a nonempty consistent label per completed product. Older files show Uncategorized. Select All dates for $69.00 across four orders. For forecasting, restore the built-in synthetic demo or use at least 56 days.

The optional Power BI tab uses a separate private Microsoft report. Follow the [Desktop, database and deployment guide](powerbi/README.md) for SQL views, Power Query, DAX, theme, row-level security and publishing. After publishing, configure POWERBI_TENANT_ID, POWERBI_CLIENT_ID, POWERBI_CLIENT_SECRET, POWERBI_WORKSPACE_ID, POWERBI_REPORT_ID and POWERBI_DATASET_ID on FastAPI only. Restart the API and verify two-account isolation. Without these settings the app's own analytics remain available.

## Validate
Run `.venv/bin/python -m pytest -q`. Set TEST_DATABASE_URL only for an empty disposable PostgreSQL database. With local services running, run `node apps/web/smoke.mjs` using Chromium (set CHROME for another path). This creates disposable local accounts. For the public demo, the Public dashboard verification workflow uses a fresh synthetic session, replaces only its own data and signs out. It skips account creation. For frontend development use npm run dev in apps/web while the API is running.

## Data contract
Download the template in Data sources. USD cents only. Use one item per order/product pair and consistent buyer, status and offset-aware timestamp per order. Completed lines count quantity × price less line discount. Refunded and cancelled orders contribute zero. Partial refunds unsupported. Up to 10,000 items, 2 MB, 731 calendar days. Days without completed orders inside the observed span count as zero. Windows end at the last completed order. Back up before an import, which replaces the active dataset, scenarios and model results.

## Model evidence
On the seeded synthetic evaluation window, the median of the last three matching weekdays reduced WAPE from 21.92% to 16.57% versus weekly persistence. Model selection uses the prior fortnight. These dates were also examined during earlier development. Real-world performance is unknown. Both churn models failed the gate. See [experiment notes](learning/04-ml-experiments.md).

## Deployment

The live demo uses one Render service for the static Next.js dashboard, FastAPI and the forecast worker, with Neon PostgreSQL in Singapore. See the [database runbook](docs/neon-operations.md) for verification and rollback boundaries. The Render service uses manual deployment. Use bash render-build.sh for its build and the start command in render.yaml. Use /health/live for platform probes. Verify both the homepage and /health/ready, then run Public dashboard verification. The independent Vercel option below requires permission to create a project.

1. Review current pricing and limits. Use a private PostgreSQL database with backups. Render requires DATABASE_URL. Use render.yaml from this repository as a Blueprint, supplying the database URL securely. The service runs a single API process with an embedded worker. Verify HTTPS /health/ready before continuing.
2. Optionally import this repository in Vercel with root directory apps/web, Next.js preset and Node 24. Set API_ORIGIN to the Render HTTPS origin without a trailing slash before building. Verify the same-origin session cookie, metrics, forecast, import and sign-out using synthetic data. Record a public URL only after verification.
3. Stop writes before rollback. Restore a matching backup into a separate database, redeploy the corresponding API version and revert the frontend deployment. Validate before switching traffic. Database bootstrap creates missing tables only. Future schema changes need explicit migrations.

## Limits
This is a prototype. The analyst supports three deterministic lookups. There is no connected LLM, managed identity, team access, account recovery, billing, blob archive, calibrated prediction interval or production monitoring. Throttling is process-wide, and worker availability depends on the web process. Complete security, privacy, capacity and retention reviews before accepting real customer data. See [learning notes](learning/00-project-map.md).
