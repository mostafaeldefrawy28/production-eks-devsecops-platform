# Incident runbooks

> **Current mode (2026-11-04): AWS deployment is intentionally deferred.**
> This is a future design/operations reference. Do not configure an AWS profile,
> log in, run a live AWS plan, provision or destroy cloud resources in this phase.
> Use the [portfolio assessment](portfolio-assessment.md) for current evidence and limitations.

Scope the environment before acting. Examples assume release `platform-app` in
`platform-staging`; change both only after checking context. Capture timestamps,
commit/image, affected users/endpoints and recent changes in the incident record.
Do not copy Secret values, Authorization headers or full datasource URLs into it.
Use private connectivity for cluster commands and the public hostname for edge checks.

```bash
kubectl config current-context
export NS=platform-staging
kubectl -n "$NS" get deploy,pods,svc,endpointslices,hpa,pdb -o wide
kubectl -n "$NS" get events --sort-by=.lastTimestamp
```

## Application unavailable

**Trigger/detection:** synthetic/API check fails, no-ready-replicas alert, Argo
Degraded or missing endpoints. Distinguish DNS/TLS, ALB and workload failure.

**Investigation:** `curl -v --connect-timeout 5 "https://$APP_HOST/api/status"`;
inspect certificate/hostname and HTTP status. Inspect rollout, pods, EndpointSlices,
then `kubectl -n "$NS" logs deploy/platform-app --tail=100 --timestamps`.
Compare Git's image/config with Argo's revision. Check readiness directly by
port-forward from an operator machine if policy permits.

**Recovery:** revert the identified bad promotion/config through a reviewed PR;
restore the failing dependency if all pods are unready. Add capacity only when
Pending events show scheduling pressure. Avoid restarting all replicas together.

**Validation/prevention:** Argo Synced/Healthy, rollout complete, nonempty ready
endpoints, healthy ALB targets, repeated API success and no elevated errors for
at least the alert's evaluation window. Add a regression case for the root cause.

## HTTP 502/503

**Trigger/detection:** ALB 5xx, HTTP errors or readiness failures. HTTP 502 often
indicates target connection/reset/protocol trouble; 503 often indicates no healthy
target. Confirm using actual ALB target reason codes rather than assuming.

**Investigation:** verify Service `targetPort=http`, container port 8080 and
readiness path. `kubectl -n "$NS" describe ingress platform-app`;
`kubectl -n kube-system logs deploy/aws-load-balancer-controller --tail=100`.
Use `aws elbv2 describe-target-health --target-group-arn "$TARGET_GROUP_ARN"`.
Inspect pod readiness, backend SG rules, actual ALB subnet source CIDRs in the
NetworkPolicy, and target registration. The controller pod is not the source of
ALB user traffic. Public `/actuator/*` returning 404 is intentional; ALB checks
the pod readiness path directly.

**Recovery:** fix the identified port/path/protocol, controller IAM or SG/policy
configuration through Git/Terraform. Roll back the recent rollout when it caused
unhealthy targets. Do not open all inbound ports to diagnose a single path.

**Validation/prevention:** targets healthy across expected AZs, HTTP→HTTPS redirect,
API 200, actuator externally 404; add an ALB-to-pod traffic probe to acceptance.

## Pod CrashLoopBackOff

**Trigger/detection:** restart alert or BackOff events.

```bash
kubectl -n "$NS" describe pod "$POD"
kubectl -n "$NS" logs "$POD" --previous --tail=100 --timestamps
kubectl -n "$NS" get pod "$POD" -o jsonpath='{.status.containerStatuses[*].lastState}'
```

**Investigation:** distinguish application startup/Flyway/config errors, missing
Secret keys, OOMKilled, image/architecture problems and probe kills. Verify Secret
and ExternalSecret **status/key names** without printing values. DB access failures
at startup can prevent Flyway initialization; readiness/liveness isolation only
applies once the process has started successfully.

**Recovery:** correct the specific input or migration, restore dependency access,
or revert the incompatible image/config. Raise a memory limit only after confirming
OOM and comparing heap/container usage. Deleting a pod alone does not fix a bad
specification.

**Validation/prevention:** rollout ready, no restart-counter growth during a
representative interval; preserve previous logs and add startup/config tests.

## High CPU usage

**Trigger/detection:** CPU/request ratio alert, HPA scaling or high p95.

```bash
kubectl -n "$NS" top pods --containers
kubectl -n "$NS" describe hpa platform-app
kubectl top nodes
```

**Investigation:** compare request rate, p95/errors, CPU throttling and recent
code/config changes. Check `kubectl get apiservice v1beta1.metrics.k8s.io` for
HPA metric failures. Pending replicas suggest node capacity; HPA does not add
nodes. Check DB pool pressure before increasing pod count.

**Recovery:** stop/reduce the test load, revert the regression, or scale within
measured CPU/node/DB limits through Git. Restore metrics-server if HPA has no
metrics. Do not hide sustained saturation by raising the alert threshold.

**Validation/prevention:** workload meets the chosen latency/error gates, HPA is
stable, pods fit available nodes, CPU/throttling returns to baseline. Repeat k6
at the incident load and capture capacity observations.

## High memory usage

**Trigger/detection:** working-set/request ratio, OOMKilled correlated with a
restart, node MemoryPressure, or Java allocation/GC pressure.

**Investigation:** inspect `top pods`, last termination reason, restart counter,
heap/JVM metrics and requests/limits. JVM MaxRAMPercentage is 75%; reserve enough
container headroom for metaspace, native memory and threads. Compare steady-state
usage with traffic and rollout changes; requests are scheduling reservations,
not kill thresholds. Avoid heap dumps containing customer data in public evidence.

**Recovery:** reduce load or revert the leaking version. Adjust limits/requests
and node capacity together only when measurements justify it. Use bounded
diagnostic sampling; do not OOM every replica for an experiment.

**Validation/prevention:** stable working set/GC over a soak interval, no new OOM
restarts, adequate node allocatable memory; add a representative soak test.

## Database connectivity failure

**Trigger/detection:** persistent API 503, readiness 503, Hikari timeouts, startup
migration failure. Liveness should stay UP for a running process when DB fails.

**Investigation:** confirm RDS availability, events/failover/maintenance, DNS and
current endpoint. Check application SG source and private 5432 egress, NetworkPolicy
DB CIDRs (including failover AZs), TLS hostname/CA path and credential rotation.
Use `kubectl -n "$NS" describe externalsecret platform-database` and SecretStore
status. With a secured operator role and `psql`, test TLS connectivity separately.
Inspect RDS connection count and pod-count × pool size, including rolling surge.
Never solve an auth failure by handing the app the master secret.

**Recovery:** restore the failed network/secret/CA input, roll pods after a
coordinated credential refresh, or complete RDS failover/recovery. For exhausted
connections, reduce demand/pool/pod count safely before increasing DB size.
Use [PITR](disaster-recovery.md) only for data loss/corruption, not transient access.

**Validation/prevention:** readiness recovers, liveness remains stable, authorized
create/get/list works and unauthorized access is 401; measure connection margin.
Rehearse rotation, connection limits, CA renewal and failover.

## Failed deployment

**Trigger/detection:** progress deadline exceeded, Argo OutOfSync/Degraded,
ImagePullBackOff, unschedulable surge or readiness regression.

**Investigation:** inspect Argo diff/revision, rollout events, image URI/tag and
ECR existence, pull permissions/egress, config checksums, quota and PDB. Verify
architecture compatibility and image still retained. PDB controls voluntary
eviction, not a broken rollout or node failure.

**Recovery:** revert the promotion/config in Git and reconcile. For a bad migration,
stop and assess backward compatibility; never automatically apply a down migration.
Resolve missing ECR image or private registry access rather than adding pull
credentials for public repositories.

**Validation/prevention:** correct image revision, complete rollout, ready endpoint
count and functional API/DB checks. Capture rollback duration and retain known-good
images; test additive migrations against the previous application version.

## CI pipeline failure

**Trigger/detection:** required validation/scan/Sonar/publish job fails or promotion
PR is absent. A failed release must leave the watched deployment values unchanged.

**Investigation:** identify the first failure. Re-run its exact local command.
Distinguish syntax/test failures, scanner findings, external tool download/network,
Sonar connectivity/Quality Gate, artifact checksum, protected environment approval,
OIDC audience/subject, ECR IAM/tag immutability and PR token permissions. For OIDC,
compare configured repository/environment claims, including immutable IDs, without
printing the token. Main-only guards and absent approval are expected blocks.

**Recovery:** fix the underlying issue through review. Re-run a fresh release;
unique run/attempt tags avoid immutable-tag overwrite. If publication succeeded
but PR failed, inspect ECR evidence and create/retry a reviewed promotion proposal.
Do not bypass a scanner with `continue-on-error` or push directly to main.

**Validation/prevention:** all gates and artifact integrity pass; proposed diff
changes only intended environment image values; Argo only deploys after merge.
For built-in-token PRs, account for Actions' event suppression and require the
appropriate manual validation or restricted App token workflow.
