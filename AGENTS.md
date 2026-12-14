# DecisionOS repository instructions

Read `docs/DecisionOS_Codex_Engineering_Playbook.pdf`, `PLANS.md` (once created), and the current repository before implementing. If PDF reading is unavailable, ask for its text or use the supplied specification in an accessible format. Treat the playbook as proposed requirements, not proof of implementation.

## Work cycle
1. Inspect git status, environment, existing code and authorized integrations without writes. Prepare a phase plan, risks, tests and acceptance criteria. Obtain approval for scope.
2. Implement the approved phase using small, reviewable changes. Use Next.js/TypeScript on Vercel, FastAPI/Python API and worker on Render, PostgreSQL, Redis-compatible queue and private object storage. Record justified deviations in ADRs.
3. Reproduce bugs, write regression tests, fix root causes, run relevant checks, inspect the UI, and review the diff. Never claim unexecuted tests, invented metrics or deployments. Keep tenant authorization, secrets, quotas and data validation enforced server-side.
4. Update documentation and learning notebook before closing every phase. Report actual commands/results, changed files, limitations and next phase. Stop at the approved boundary.
5. Obtain separate approval before external commits/pushes, paid resources, production deployments, shared migrations, secret changes or destructive actions. Never bypass approvals. If integration access is missing, give exact manual steps.

## Mandatory learning notebook
Maintain `learning/00-project-map.md`, `01-fundamentals.md`, `02-build-journal.md`, `03-code-walkthroughs.md`, `04-ml-experiments.md`, `05-debug-diary.md`, `06-interview-bank.md`, `07-demo-script.md`, `08-my-understanding.md`.
For each phase record date, git SHA, problem, beginner explanation, design alternatives, actual paths/functions, data flow, code snippets, commands and observed results, bugs and fixes, limitations, next steps. Include five conceptual and five implementation questions, two debugging scenarios, one design tradeoff, a practical exercise and teach-back checklist. Provide difficult concepts in simple Hinglish and interview-ready English. Distinguish planned, implemented, tested, deployed and personally understood. Never invent personal contributions or expose secrets.

## Engineering gates
Use synthetic demo data, temporal ML splits, baseline comparisons, actual model metrics, grounded AI tool calls with validated schemas, and deterministic scenario calculations. No arbitrary SQL or cross-tenant data access. Maintain locked dependencies, migrations, CI, test evidence, operational runbooks and rollback procedures. Keep billing in sandbox until authorized. Verify actual provider capabilities and costs before provisioning.
