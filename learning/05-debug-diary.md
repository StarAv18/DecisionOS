# Debug diary
- Empty remote after environment switch. A configuration snapshot cannot substitute for versioned source. Verify remote SHA after pushing.
- Weekly persistence copies unusual days into the following week. A median of three matching days reduced the measured error. test_late_data_cannot_change_selection zeros the evaluation window and verifies selection independence.
- Incident A. A worker crashes after claiming a job. Verify expired leases are reclaimed in test_recover. Explain why the old lease cannot publish.
- Incident B. Orders double but sales stay correct. Compare item rows with unique receipt IDs in test_accounts.

## 2026-12-14 · Hosting
The first Render release returned 200 on /health/ready but 404 on /. API readiness alone cannot establish a working dashboard. The Vercel API permitted user lookup but denied project creation. For one-host deployment we export the Next app in render-build.sh, register API routes first and mount only apps/web/out as static files. Local verification on port 8150 passed the browser journey. Run the hosted check independently after release. A separate Vercel build still uses rewrites.
