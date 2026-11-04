-- Run once as the RDS DBA against database platform, from private connectivity.
-- Set this login's password interactively with psql \password platform_app.
-- The application cannot read the RDS-managed master secret.
CREATE ROLE platform_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION;
GRANT CONNECT ON DATABASE platform TO platform_app;
CREATE SCHEMA platform AUTHORIZATION platform_app;
ALTER ROLE platform_app SET search_path TO platform;
