# Defer Redis until needed

Status: implemented in source, 2026-11-02; cloud runtime validation remains separate.

## Decision

Do not provision Redis or add a cache client now.

## Why

The bounded API has no measured expensive repeated query, session or distributed rate-limit requirement. PostgreSQL and bounded queries suffice.

## Trade-offs

Cannot claim cache invalidation or Redis HA evidence. Add it only with a measured use case, failure/degradation behavior, metrics, expiry/invalidation and cost justification.
