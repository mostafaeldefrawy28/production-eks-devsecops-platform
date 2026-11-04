# Promtail to Grafana Alloy Migration

> Update 2026-11-02: opt-in Alloy values and an Argo example now exist. See [current migration steps](monitoring.md#centralized-logs-and-alloy-cutover). Cutover/label/replay parity still need runtime validation.

## Decision

The current EKS implementation keeps its existing Loki + Promtail path so Phase 0 does not break a validated workflow. Promtail is now a legacy compatibility path in this repository.

All new logging work for the on-prem HA Kubernetes platform must use Grafana Alloy. Do not create a second Promtail deployment under `onprem/`.

## Migration Goals

- Preserve the labels used by current Grafana/Loki queries.
- Avoid duplicate ingestion during anything longer than a short comparison window.
- Keep credentials and tenant configuration outside Git.
- Make rollback possible without changing application workloads.

## Proposed EKS Migration Sequence

1. Inventory current Promtail scrape targets, relabel rules, namespaces, and Loki labels.
2. Translate those rules into an Alloy configuration in a separate change.
3. Deploy Alloy with a temporary distinguishing label such as `collector=alloy`.
4. Compare log volume, Kubernetes metadata, query results, ingestion errors, and resource use.
5. Update saved queries and alerts only if label parity cannot be maintained.
6. Stop Promtail after the acceptance window, then verify Loki ingestion continues through Alloy.
7. Remove Promtail only in a dedicated migration change with rollback evidence.

## Acceptance Criteria

- Logs from `platform-app` appear in Loki through Alloy.
- Namespace, pod, container, application, and environment labels remain queryable.
- No sustained duplicate ingestion is present.
- Alloy reports no authentication, backpressure, or dropped-entry errors.
- Existing dashboards and alerts continue to work or are intentionally migrated.

## Rollback

If Alloy ingestion fails:

1. scale Alloy down;
2. restore or scale Promtail back up;
3. verify recent `platform-app` logs in Loki;
4. record the failed Alloy configuration and error evidence before retrying.

Do not run both collectors indefinitely. A short, measured dual-run is only for parity validation.

## Portfolio Evidence

- Alloy workload healthy.
- Alloy configuration showing Kubernetes discovery and Loki write destination with secret references redacted.
- Loki query showing real `platform-app` logs with Kubernetes labels.
- Before/after collector health and ingestion-rate comparison.
