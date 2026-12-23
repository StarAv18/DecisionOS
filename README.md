# DecisionOS

**E-commerce analytics, sales forecasting and decision support.**

DecisionOS turns order-level data into actionable business insights through an interactive dashboard, predictive models and what-if simulations.

[Live demo](https://decisionos-api-32lj.onrender.com/) · [Live test report](https://github.com/StarAv18/DecisionOS/actions/runs/51386012180) · [Sample dataset](powerbi/example.csv)

![DecisionOS dashboard](docs/dashboard.webp)

## Features

- **Business analytics:** Net sales, orders, average order value, customer metrics and product performance, with date and category filters.
- **Sales forecasting:** Next-day sales estimates, baseline comparison and rolling forecast evaluation.
- **Customer retention:** A machine learning watchlist ranking customers by their risk of inactivity over the next 60 days.
- **Scenario simulator:** Evaluate the potential impact of pricing, demand, marketing and cost changes.
- **AI analyst:** Ask supported business questions using verified workspace metrics, or enable optional on-device Qwen2.5 inference.
- **Data management:** Validated CSV imports, persistent workspaces, session authentication and downloadable reports.
- **Power BI:** Optional private report integration and a [Power BI Desktop project](powerbi/README.md).

## Model evaluation

| Metric | Result |
| --- | ---: |
| Weekly persistence baseline WAPE | 21.92% |
| DecisionOS forecasting WAPE | 16.57% |
| Relative forecast error reduction | 24.41% |
| Inactive customers among top 50 ranked | 33/50 (66%) |
| Evaluation cohort inactivity rate | 52.94% |

Forecasting uses historical weekday patterns with rolling evaluation. Customer inactivity scoring uses recency, order frequency and spend, with temporal evaluation and minimum performance gates.

Results are from synthetic data used during development; they do not establish real-world accuracy. See [ML experiment notes](learning/04-ml-experiments.md).

## Architecture

```mermaid
flowchart LR
    A[Order CSV / Demo data] --> B[FastAPI validation]
    B --> C[(PostgreSQL)]
    C --> D[Analytics and ML worker]
    D --> C
    C --> E[FastAPI endpoints]
    E --> F[Next.js dashboard]
    F --> G[Reports and scenario insights]
```

| Layer | Technology |
| --- | --- |
| Frontend | Next.js, React, TypeScript |
| Backend | Python, FastAPI, SQLAlchemy |
| Machine learning | scikit-learn, NumPy, SciPy |
| Database | Neon PostgreSQL; SQLite for local development |
| AI | Qwen2.5 0.5B Instruct, wllama |
| Deployment & testing | Render, GitHub Actions, pytest, Playwright |

## Getting started

Open the [live demo](https://decisionos-api-32lj.onrender.com/), explore the synthetic workspace and run a forecast. You can also import the sample CSV under **Data sources**.

For local development, install Python 3.12, Node.js 24 and uv, then run:

```bash
git clone https://github.com/StarAv18/DecisionOS.git
cd DecisionOS
bash install.sh
bash run.sh
```

- Dashboard: http://localhost:3000
- API documentation: http://localhost:8100/docs
- Database readiness: http://localhost:8100/health/ready

The local application defaults to SQLite. PostgreSQL can be configured through the private `DATABASE_URL` environment variable.

## Testing

```bash
.venv/bin/python -m pytest -q
node apps/web/smoke.mjs
```

Run the browser test with local services running and Chromium installed (set `CHROME` to its executable if necessary).

The hosted synthetic browser test on 23 December 2026 passed dashboard calculations, forecasting, analytics filters, scenario simulation, CSV import, persistence after reload, report export, mobile layout and logout.

## Notes

DecisionOS is a prototype intended for synthetic data. Forecasts require at least 56 days of history; inactivity scoring requires sufficient historical customer activity. Live Power BI embedding requires separate Microsoft configuration, and optional local AI requires a compatible browser and model download.

[Project documentation](learning/00-project-map.md) · [Database operations](docs/neon-operations.md) · [Power BI guide](powerbi/README.md)
