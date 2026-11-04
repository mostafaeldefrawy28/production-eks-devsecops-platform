-- Official postgres image creates platform_app as its local administrator.
-- Production uses bootstrap.sql to create a separate restricted application role.
CREATE SCHEMA IF NOT EXISTS platform AUTHORIZATION platform_app;
