# Monitoring and logging

Existing kube-prometheus-stack 54.2.2 and loki-stack 2.10.3 are preserved for
compatibility with capacity/policy tests and historical evidence. They are pinned
legacy dependencies, not a claim that every component is current or runtime
validated. A major chart/storage upgrade should be a staged migration.

## Signals and provisioning

Application `/actuator/prometheus` exposes Micrometer counters and HTTP histogram
buckets, verified by the application tests. The ServiceMonitor selects the actual
chart Service/release in the app namespace. Prometheus dashboards are provisioned
by `monitoring/grafana/kustomization.yaml` and discovered with the dashboard label.
The monitoring Application now includes `monitoring/rules` so the app alerts are
actually desired GitOps resources. The old rule filename is a symlink to the
single canonical source rather than a second copy.

Watch availability, restart growth, CPU, working-set memory, p95, HTTP 5xx,
desired/available replicas, node health and storage. Error-rate and p95 alerts
retain the namespace dimension. OOM reason is a gauge; the rule correlates it
with a restart-counter increase instead of taking `increase()` of the reason.
No-ready-replicas covers a deployment with no scrapeable endpoints. Absence of
all monitoring still needs an **external** synthetic/dead-man signal.

Example queries (scope environment/namespace during investigation):

```promql
sum by(namespace) (rate(http_server_requests_seconds_count{application="platform-app"}[5m]))
histogram_quantile(0.95, sum by(namespace,le) (rate(http_server_requests_seconds_bucket{application="platform-app"}[5m])))
sum by(namespace) (rate(http_server_requests_seconds_count{application="platform-app",status=~"5.."}[5m]))
  / clamp_min(sum by(namespace) (rate(http_server_requests_seconds_count{application="platform-app"}[5m])), 0.001)
kube_deployment_status_replicas_available{namespace=~"platform-.*",deployment="platform-app"}
```

Metrics-server serves HPA resource metrics and is separate from Prometheus.
Install/sync its Application and validate the APIService before treating HPA as
working. HPA max replicas can exceed node capacity; no node autoscaler is present.

## Alert delivery and access

Populate Grafana admin and Alertmanager receiver credentials outside Git using
the existing `monitoring/secrets/README.md`. An alert rule loading successfully
is not proof that SMTP/Slack/PagerDuty delivery works. Use a controlled test alert,
verify firing→receiver→resolved and record timestamps. Set actionable routing and
ownership for the actual environment, replacing legacy notification placeholders.

Keep Grafana/Prometheus/Alertmanager/Loki behind private access; port-forward as
an authorized operator. Application ALB blocks public actuator routes while its
target health checks use readiness directly. Monitoring NetworkPolicies include
explicit expected paths, but CNI/hostNetwork behavior and API CIDRs need runtime
probes. Infrastructure collectors require host access: the monitoring namespace
permits privileged workloads; restrict deployment privileges there and keep app
namespaces under restricted Pod Security.

## Centralized logs and Alloy cutover

The preserved default collector is Promtail with single-tenant Loki. Promtail is
[end of life](https://grafana.com/docs/loki/latest/send-data/promtail/) and should
not be chosen for a new production deployment. A concrete replacement lives at
`monitoring/alloy/values.yaml` with chart 1.15.0. It runs one non-root Deployment,
uses Kubernetes log APIs without privileged host log mounts, discovers platform
and monitoring pods, and sends namespace/pod/container/app labels to the existing
Loki endpoint. It adds API-server streaming load and is not an HA/scalable
collector design; its state/replay behavior must be tested on collector restart.

Review/copy `gitops/argocd/alloy.yaml.example`, set the actual repository URL,
sync it explicitly, and compare source pods/labels/volume. For a short parity
window both collectors may duplicate logs. Add
`monitoring/alloy/disable-promtail.yaml` **last** to the Loki chart valueFiles for
the chosen monitoring Application; sync, then remove the obsolete Promtail
PodMonitor and decide how to transition its alerts. Avoid sustained double
collection. To roll back, disable Alloy and remove the override to restore
Promtail temporarily while investigating; document the EOL risk.

Example Grafana Explore queries:

```logql
{namespace="platform-staging", app="platform-app"}
{namespace="platform-staging"} |= "ERROR"
{namespace="monitoring"} |= "error"
```

Promtail's actual chart-generated labels may differ: inspect real streams rather
than assuming parity from a rendered config. Verify fresh timestamps, missing
pods, collector errors/dropped entries and duplicates. Neither Helm rendering
nor a screenshot of an old stream proves new ingestion. The old Loki chart's
storage/retention deletion behavior still needs verification and migration to a
supported chart/object-storage layout before serious production use.
