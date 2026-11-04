# Failure experiments

The [local runtime results](container-validation.md) now cover SIGKILL, bad
readiness/image, CPU throttling, DB outage and local proxy 502/503. Those
experiments do not establish the AWS behavior described below.

These are **planned staging experiments**, not completed cloud incident reports.
Do not execute them against production or a shared cluster. Use a disposable
staging environment, observe baseline readiness/metrics/logs, record the current
Git/image revisions and define recovery before injection. Bound each experiment
and stop when unrelated workloads degrade. Inspect `kubectl config current-context`
and `export NS=platform-staging`. The commands below are examples requiring actual
pod names and controlled experiment branches.

## Recording an experiment

Record: scope/time, starting state, hypothesis, exact injection, detection delay,
symptoms, commands/outputs, confirmed root cause, recovery change/time, functional
validation and preventive action. RPO/RTO are measured observations or clearly
labeled targets, never fabricated. Save sanitized evidence under ignored `reports/`.

| Scenario and bounded injection | Symptoms / detection | Investigation and expected cause | Recovery / validation / prevention |
|---|---|---|---|
| Pod crash: delete one known app pod, `kubectl -n "$NS" delete pod "$POD"`; do not delete all replicas | One replica disappears; replacement appears; watch deployment availability and API errors | `get pods -w`, deployment events, replica count. Expected cause: deliberate pod removal, not application crash | ReplicaSet recreates pod. Confirm ready replicas and uninterrupted API; PDB is not protection from direct pod deletion. Maintain spare replicas and scheduling headroom |
| CrashLoop: on an experiment Git branch set an invalid Java startup option for one staging rollout | BackOff, restart growth, prior logs; startup probe may never pass | `describe pod`, `logs --previous`, termination reason. Expected invalid runtime argument | Revert experiment commit, sync Argo; stable restarts/readiness. Validate startup settings in CI |
| Bad image deployment: promote a deliberately nonexistent tag in staging | ImagePullBackOff and rollout stalled; old replicas should remain available | Events, exact tag/registry, ECR describe-images. Expected nonexistent artifact | Revert tag change through Git; rollout complete and desired image pulled. Promotion must only reference published scanned artifact |
| Failing readiness: staging Git change points readiness to `/not-a-health-endpoint` | New pods live but unready, no healthy endpoints for them, rollout stops | `describe pod`, probe status, service endpoints; expected probe path mismatch | Revert probe change; confirm old/new availability and ALB health. HTTP health path contract belongs in release validation |
| CPU saturation: run the provided k6 arrival test for a fixed 2-minute hold and a measured, bounded rate | CPU/p95/possibly HPA increase; thresholds may fail | `top pods`, `describe hpa`, throttling and node capacity; expected demand exceeds available CPU | Stop k6, allow scale down, validate latency/errors. No node autoscaler is installed; size nodes and DB connections before raising HPA maxima |
| Memory pressure: reduce memory limit below measured startup/working set on a staging experiment branch | OOMKilled/restart events; possible node pressure if poorly scoped | lastState, restart counter, heap/working set, node events; expected container cgroup limit | Revert limit change and confirm stable memory/GC. Use bounded single-rollout changes; never exhaust a shared node intentionally |
| Unavailable DB: in disposable staging, temporarily block **only app 5432 egress** in its Git-managed policy | API 503/readiness DOWN; running process liveness stays UP | Compare app logs, policy diff, TLS `psql` from allowed operator host and RDS health; expected isolated network denial | Revert policy; API data unchanged, readiness returns, restart count unchanged. Test dependency-aware readiness and failover CIDRs |
| Broken configuration: change staging `database.url` to a nonexistent DB name while keeping credentials out of Git | startup/Flyway error or readiness unavailable | Pod events/logs, exact nonsecret database name; expected invalid DB input | Revert config and roll out. Add configuration/schema bootstrap acceptance tests |
| Failing CI: an experiment PR introduces a compilation error or fails a boundary test | Required check red; image publication/promotion must not occur | First failing log, DAG/needs, check ECR for no new tag and unchanged GitOps values | Fix/revert PR, all gates pass. Keep mandatory checks and reviewed workflows; do not test with actual secrets |
| Failed ALB backend: staging Git change uses a wrong healthcheck path | unhealthy targets / edge 502 or 503 | ingress/controller events and `aws elbv2 describe-target-health`; expected health check mismatch | Revert annotation, wait for healthy targets and repeated API success. Verify health paths, SGs and ALB source CIDRs in acceptance |
| Disk pressure: use a small disposable workload volume, not a node root disk; fill only to a measured warning threshold | PVC usage warning, application/storage errors if threshold exceeded | `kubectl describe pvc`, filesystem usage from a controlled diagnostic pod, kubelet volume metrics | Remove generated test file, confirm free space and write/read recovery. Set retention, expansion and alert thresholds; node DiskPressure should be observed without intentionally exhausting a shared node |

Use the corresponding [incident runbooks](runbooks.md) for deeper investigation.
For the database experiment, a process that has not yet started can fail during
Flyway and legitimately restart; the liveness/readiness claim applies to a
successfully started process losing its dependency.
