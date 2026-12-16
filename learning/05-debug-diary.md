# Debug diary
- Empty remote after environment switch. A configuration snapshot cannot substitute for versioned source. Verify remote SHA after pushing.
- Weekly persistence copies unusual days into the following week. A median of three matching days reduced the measured error. test_late_data_cannot_change_selection zeros the evaluation window and verifies selection independence.
- Incident A. A worker crashes after claiming a job. Verify expired leases are reclaimed in test_recover. Explain why the old lease cannot publish.
- Incident B. Orders double but sales stay correct. Compare item rows with unique receipt IDs in test_accounts.

## 2026-12-14 · Hosting
The first Render release returned 200 on /health/ready but 404 on /. API readiness alone cannot establish a working dashboard. The Vercel API permitted user lookup but denied project creation. For one-host deployment we export the Next app in render-build.sh, register API routes first and mount only apps/web/out as static files. Local verification on port 8150 passed the browser journey. Run the hosted check independently after release. A separate Vercel build still uses rewrites.

## 2026-12-14 · Neon migration
- The Neon key was accepted by the management API and the MCP branch lookup. Direct PostgreSQL connections from Cloud were refused. Move the transfer to the authorized Render service using its internal source endpoint and the verified Neon writer.
- The first startup aborted before any target table appeared. No raw database exceptions were logged. The successful retry used the certifi trust bundle with verify-full. The first release suppressed the driver details, so the precise original failure is unconfirmed.
- A cloud Chromium run reported an untrusted certificate even though curl verified the service. Used a disposable browser home with the environment's system-trusted proxy roots. Do not turn off TLS verification.
- Teach-back. Why might a health check keep a database awake? Har probe agar SQL chalaye, toh DB ko idle time nahi milta. Use a liveness probe for the process, then check SQL readiness separately during release verification.

## 2026-12-16 · Analytics and Power BI

Browser test could not select Category by its exact label because option text was included. Add aria-label and rerun node apps/web/smoke.mjs. If an import leaves Power BI blank, compare the refreshed scope_key with the current version and test View as. Keep the role active while debugging.

## 2026-12-16 · Retention and on-device analyst

If rankings are empty, compare AP, top-50 precision and prevalence before investigating the UI. With sparse cohorts check label counts. If AI fails to load, check browser file storage and memory, then use verified metrics. Browser automation matched the Next.js route alert too, so the fallback test now looks for the storage message. Software WebGPU timed out during generation, which motivated the CPU-based WebAssembly implementation.
