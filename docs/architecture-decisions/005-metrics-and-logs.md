# Prometheus/Grafana and staged Alloy migration

Status: implemented in source, 2026-11-02; cloud runtime validation remains separate.

## Decision

Preserve metric/dashboard/capacity contracts, enable HTTP histograms, deploy app rules through Argo and offer opt-in Alloy API collection to the existing Loki endpoint.

## Why

Reuses working monitoring and limits simultaneous migration changes while providing a concrete retirement path for the EOL collector.

## Trade-offs

Legacy charts still need modernization. API streaming trades host privileges for API load; replay/duplicate behavior needs tests. PVC logging is not regional DR, and self monitoring cannot detect total Prometheus loss.
