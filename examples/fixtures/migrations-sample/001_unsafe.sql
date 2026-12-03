-- Intentionally unsafe migration for enterprise-db-architect demo
ALTER TABLE users DROP COLUMN legacy_token;
ALTER TABLE users ALTER COLUMN age TYPE BIGINT;
CREATE INDEX idx_users_email ON users (email);
