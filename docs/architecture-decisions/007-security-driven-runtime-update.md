# Security-driven application maintenance upgrade

Status: implemented in source, 2026-11-02; cloud runtime validation remains separate.

## Decision

Move Boot 3.5.16 to 4.0.9 after a real source scan; preserve Java 17 and HTTP behavior while adapting modular starters/config/test imports.

## Why

Patched publicly available framework/dependency versions address the observed findings without CVE suppression.

## Trade-offs

Major upgrades risk regressions. Revalidate HTTP, histograms, real PostgreSQL/Flyway/auth and dependency-failure readiness. Continue base-image/dependency scanning beyond this point-in-time result.
