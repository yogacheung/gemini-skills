---
name: enterprise-db-architect
description: Architects PostgreSQL, Prisma, and Alembic database schemas with multi-tenant Row-Level Security (RLS), zero-downtime expand-and-contract migrations, connection pooling, and EXPLAIN ANALYZE index tuning, backed by a deterministic migration linter script. Don't use for application business logic or API routing (use enterprise-backend-api).
---

# Enterprise Database Architect

Use this skill when designing relational schemas, multi-tenant PostgreSQL Row-Level Security (RLS) policies, zero-downtime migrations (raw SQL, Alembic, or Prisma), connection pooling, or query index tuning.

## Core Database Standards

1. **Multi-Tenant Isolation (PostgreSQL RLS)**:
   - Include a non-null `tenant_id` on every tenant-scoped table, enable `ALTER TABLE ... ENABLE ROW LEVEL SECURITY`, and enforce `FORCE ROW LEVEL SECURITY` for non-superuser app roles.
   - Bind tenant context per transaction via `SET LOCAL app.current_tenant_id = '<uuid>'` (safe under transaction-mode pooling like PgBouncer).
2. **Zero-Downtime Expand-and-Contract Migrations**:
   - **Expand**: Add nullable columns or new tables, deploy dual-write code, and backfill in bounded batches.
   - **Index safely**: Always use `CREATE INDEX CONCURRENTLY` (outside a transaction block) so writes are never blocked.
   - **Contract**: Only drop legacy columns/tables in a later release after all running instances stop reading them.
   - Always set short `lock_timeout` (e.g., `2s`) and `statement_timeout` on DDL migrations.
3. **Connection Pooling & Limits**:
   - Place PgBouncer or RDS Proxy / Cloud SQL Auth Proxy in front of serverless or horizontally scaled APIs using transaction pooling; avoid session-level prepared statements or `SET` without `LOCAL`.
4. **Query & Index Verification**:
   - Validate hot queries with `EXPLAIN (ANALYZE, BUFFERS)` against realistic row counts; lead composite indexes with `tenant_id` or highest-selectivity equality predicates before range/sort columns.

See SQL RLS templates and expand-and-contract checklists in [references/postgres-rls-and-migrations.md](references/postgres-rls-and-migrations.md).

## Automated Migration Linter

Run the bundled stdlib Python linter against a migration file or directory before applying or merging schema changes:

```bash
python3 .agents/skills/enterprise-db-architect/scripts/lint_migrations.py ./migrations
python3 .agents/skills/enterprise-db-architect/scripts/lint_migrations.py ./migrations --json
```

Run `--help` to view all options. Resolve all `HIGH` findings (`DROP COLUMN`, `ALTER TYPE`, non-`CONCURRENTLY` index builds) or document an explicit expand-and-contract window before deploying.
