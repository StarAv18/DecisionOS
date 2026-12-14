# DecisionOS database operations

## Verify the target
Use the managed NEON_API_KEY binding with python neon_check.py. The check validates organization, project, branch and writer. A successful metadata request proves neither SQL access nor a free-plan guarantee. Check the branch expiry, account plan, compute usage, storage and retention separately. Never print connection strings or commit environment files.

## Before a transfer
Use a direct PostgreSQL URL with TLS and an empty target. Store database credentials only in private service settings. Run python migration_rehearsal.py with a disposable local PostgreSQL server and a local POSTGRES_PASSWORD. This command creates two local rehearsal databases. It commits synthetic fixtures only. Keep a recoverable source copy. Confirm the correct backup and practice restoring it before moving data.

## Transfer and rollback boundaries
1. Put the source deployment into maintenance with PAUSE_WRITES=1, verify POST returns the maintenance response and let previous instances drain. Do not accept writes through any other process. Check that jobs have completed.
2. For this release only, TRANSFER_SOURCE_URL selects the original Render database. DATABASE_URL selects the exact Neon writer validated by neon_check.py. A transfer release must have PAUSE_WRITES removed. Never point the source at another tenant or reuse this release for unrelated databases.
3. migration_rehearsal.startup_transfer verifies both hosts, reads a repeatable snapshot, creates the target table transactionally and compares each row. A rehearsal rolls back before the committed pass. Session digests and expiry are reset. A table comment marks completion and prevents re-import on restart. The marker is a restart guard, not proof that later records are unchanged.
4. Verify counts, database readiness, browser requests and that the public app actually writes to Neon. Remove TRANSFER_SOURCE_URL from the service and roll out a clean release. Never grant the deployed app the Neon management key.
5. If the copy rolls back before traffic switches, keep the source serving with maintenance removed. If Neon has accepted any writes, pause writes there first and reconcile newer changes before considering the previous database. Simply pointing back loses changes. Never drop either database during rollback.

## Free-tier operations
The deployment runs a single web process with an embedded worker. An in-process signal wakes it on enqueue. Startup drains persisted jobs and waits for expired leases. Do not scale horizontally without a shared notification mechanism. Use /health/live for frequent platform probes and /health/ready for explicit database checks. Avoid scheduled keep-alive requests. Monitor provider usage and review backups independently of branch expiration.
