# Optional RDS and separated secrets

Status: implemented in source, 2026-11-02; cloud runtime validation remains separate.

## Decision

Add PostgreSQL/Flyway for a small authenticated work-item workload. Keep RDS optional. AWS manages master credentials; a restricted app secret is initialized outside Terraform and read via exact-secret ESO IRSA.

## Why

Real persistence gives backup, TLS, migrations, readiness and dependency failures a technical purpose. RDS avoids running a DB operator just for a portfolio.

## Trade-offs

Private connectivity, cost, rotation and pool budgets add work. The demo app owns its schema for startup migrations; mature deployments should separate migration/runtime roles. ESO needs running CRDs/controllers and env changes need rollout.
