-- Safe expand-and-contract migration example
SET lock_timeout = '2s';
CREATE INDEX CONCURRENTLY idx_users_tenant_created ON users (tenant_id, created_at DESC);
-- rollback: DROP INDEX CONCURRENTLY IF EXISTS idx_users_tenant_created;
