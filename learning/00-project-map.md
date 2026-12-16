# DecisionOS learning path
2026-12-14 · Reconstructed baseline, parent SHA unavailable because the repository was unborn. Use git log --oneline to identify this revision.
1. P0 install.sh → locked requirements and Next build.
2. P1 api.py login → cookie → current → Space. Test two accounts.
3. P2 apps/web/app/page.tsx → imports → analytics_core.parse → summary → Chart.
4. P3 train → queued → work → forecast and churn. Inspect test_stale.
5. P4 answer → summary, scenario → simulate. Local deterministic subset.
6. P5 Space.log → settings, report → CSV. Partial, no billing.
7. P6 Deployment configuration prepared. Hosting unverified.

Code written with assistant support. Personal mastery remains unassessed. Use the questions and exercises before claiming independent understanding.

## 2026-12-16 · Analytics and Power BI

Analytics.tsx → GET /api/v1/analytics → bi_analytics.analyze. PowerReport.tsx → POST /api/v1/powerbi/embed → bi_embed.embed. Desktop imports the three decision_bi views independently.

## 2026-12-16 · Retention and on-device analyst

Customers reads the forecast worker’s saved churn result. Analyst.tsx sends metric questions to analyst.query through FastAPI. The optional wllama runtime runs Qwen locally in a browser worker.
