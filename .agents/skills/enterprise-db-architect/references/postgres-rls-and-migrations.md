# PostgreSQL RLS, Zero-Downtime Migrations & Indexing Reference

Production blueprints for multi-tenant PostgreSQL, Prisma, and Alembic workflows.

## 1. Multi-Tenant Row-Level Security (RLS) Template

```sql
CREATE TABLE invoices (
  id         UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  tenant_id  UUID NOT NULL,
  amount_cts BIGINT NOT NULL CHECK (amount_cts >= 0),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX CONCURRENTLY idx_invoices_tenant_created
  ON invoices (tenant_id, created_at DESC);

ALTER TABLE invoices ENABLE ROW LEVEL SECURITY;
ALTER TABLE invoices FORCE ROW LEVEL SECURITY;

CREATE POLICY invoices_tenant_isolation ON invoices
  USING (tenant_id = current_setting('app.current_tenant_id', true)::uuid)
  WITH CHECK (tenant_id = current_setting('app.current_tenant_id', true)::uuid);
```

Per-request transaction setup (PgBouncer transaction-pooling safe):

```sql
BEGIN;
SELECT set_config('app.current_tenant_id', $1, true);
-- execute tenant-scoped queries
COMMIT;
```

## 2. Expand-and-Contract Migration Sequence

| Phase | Action | Lock Risk |
| :--- | :--- | :--- |
| **1. Expand** | Add nullable column / new table; deploy app writing both old + new | Minimal (brief metadata lock; set `lock_timeout = '2s'`) |
| **2. Backfill** | Update historical rows in batches of 1,000–5,000 rows with `sleep` / throttling | None (no long locks or WAL spikes) |
| **3. Validate** | Add `CHECK (...) NOT VALID` then `VALIDATE CONSTRAINT` (`SHARE UPDATE EXCLUSIVE`) | Safe (does not block reads/writes) |
| **4. Switch** | Deploy app reading exclusively from the new column/table | None |
| **5. Contract** | Drop legacy column/table in a subsequent release after rollback window closes | Low once unused |

## 3. Destructive Lock Patterns to Avoid

- **`CREATE INDEX` without `CONCURRENTLY`**: Acquires `SHARE` lock, blocking all `INSERT`/`UPDATE`/`DELETE` until build completes.
- **`ALTER TABLE ... ALTER COLUMN ... TYPE ...`**: Rewrites the entire table under `ACCESS EXCLUSIVE` lock.
- **`DROP COLUMN` in the same deploy as code removal**: Breaks older pods still running during a rolling deploy.
- **Unbounded `lock_timeout`**: A queued `ACCESS EXCLUSIVE` DDL waits behind a long query and blocks every subsequent query behind it.

## 4. `EXPLAIN (ANALYZE, BUFFERS)` Triage Checklist

1. Check `Seq Scan` on tables `> 10k` rows with selective `WHERE` clauses.
2. Check `Rows Removed by Filter` vs. `Actual Rows` (high ratio indicates missing composite index column).
3. Check `Shared Hit` vs. `Shared Read` buffers to spot working-set cache misses.
4. For composite B-tree indexes, order columns: `(tenant_id, equality_cols..., range_or_sort_col)`.
