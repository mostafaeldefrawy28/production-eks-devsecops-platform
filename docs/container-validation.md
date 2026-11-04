# Docker and local Kubernetes validation — 2026-11-02

> AWS execution is intentionally deferred. These dated local results are
> preserved as evidence; current [portfolio scope](portfolio-assessment.md)
> authorizes no cloud/profile work.

The existing platform was exercised locally, without provisioning AWS. The
final Compose and kind fault suites ran again after the application image fix.
[Sanitized machine-readable evidence](validation/container-kind-results-2026-11-02.json)
records observed results; [reproduction and teardown](../validation/README.md)
contains the disposable fixtures. Raw outputs remain in ignored
`reports/validation-pass/`; credentials, kubeconfig and Terraform plans are not
publication artifacts. No changes were pushed or committed by this pass.

## Observed runtime results

| Experiment | Actual observation |
|---|---|
| Full Compose fixture | App, PostgreSQL 17, local NGINX, Prometheus, Alertmanager, Grafana, Loki and Alloy ran together; published ports bound to loopback |
| Empty database | Zero application tables before startup; Flyway V1 applied successfully; role had no superuser, database-creation or role-creation privileges |
| API boundary | 20 persisted records; unauthorized request 401; local edge status 200; public actuator 404 |
| Observability | Prometheus scrape up=1 and HTTP histograms; provisioned Grafana dashboard plus Prometheus/Loki datasources; app log ingestion through Alloy to Loki |
| DB unavailable, Compose | Readiness 503, liveness 200 and data API/edge 503; DB return restored 200 and identical 20 records without changing app container start time/restart count |
| App stopped, Compose | Local NGINX 502; real Prometheus alert received by Alertmanager; restart restored 200; migration history still had a single successful V1 |
| App SIGKILL, kind | Same pod UID, exit 137, restart count 0→1; **1 non-200 out of 589 concurrent observed HTTP requests**; recovered 200 |
| Bad readiness, kind | New replica failed readiness with probe event; rollout did not complete; two old replicas remained ready and edge returned 200; rollback restored desired state |
| Bad image, kind | New replica reached `ErrImageNeverPull` under the preloaded-image fixture; old replicas served 200; rollout blocked and rollback succeeded |
| CPU saturation, kind | 15.59 seconds; 500m cgroup limit; measured 0.494 CPU cores and 153 additional throttled periods; edge returned 200 after load |
| No backends, kind | Scaling app to zero produced local NGINX 502; restoring two replicas recovered 200 and retained five fixture records |
| LocalStack/registry | Original smoke flow built, pushed, checked the tag and pulled the application image; registry mode made no AWS calls |

The Compose DB experiment lasted 11.58 seconds in total; that is not a measured
RTO. The crash test proves recovery with an observed transient error, not zero
downtime. Bad readiness/image used the real Helm chart's `maxUnavailable: 0`.
The CPU case proves saturation/throttling, **not HPA scaling**. Recovery/rollback
in kind was imperative, not Argo reconciliation.

## Measured k6 read workload

The final patched-image run targeted the local Compose proxy at
`http://127.0.0.1:18083`. The script mixes `/api/status` with authenticated
`/api/work-items?limit=20` every fifth per-VU iteration. Exact per-endpoint
counts/latencies were not exported: the p95 below is for the aggregate workload,
not DB reads alone. Configured peak was 50 iterations/second: 10-second ramp,
40-second hold and 5-second cooldown.

| Metric | Observed |
|---|---:|
| HTTP requests | 2,380 |
| Achieved average request rate | 43.2731 requests/second |
| HTTP request duration p95 | 11.7390 ms |
| HTTP request duration mean / max | 5.0855 / 95.0807 ms |
| Failed HTTP request rate | 0% |
| Payload checks | 4,760 passed; 0 failed |
| Dropped iterations | 0 |
| k6 exit code | 0 |

Achieved average includes ramp/cooldown and differs from the configured peak.
This is a short loopback read smoke on one machine, not an AWS benchmark,
capacity estimate, soak test, write-load result or availability SLO. It was run
after fault recovery; zero k6 errors do not erase the separate crash-test error.

The original pass observed 12 logical CPUs and approximately 8 GB Docker VM
memory on this shared laptop; app/DB Compose memory limits were 512/256 MiB,
without an app CPU quota. k6 2.3.0 preallocated five VUs; summary recorded at most
one active VU. On 2026-11-04, follow-up inventory identified an Intel i5-10500H,
6 cores/12 threads, Ubuntu 26.04 x86_64/WSL2 and 7.64 GiB WSL-visible memory.
These detailed host fields were captured after a restart, not in the original
benchmark. The [README context](../README.md#local-benchmark--2026-11-02) and
[pre-deployment status](validation/aws-predeployment-status-2026-11-04.json)
preserve this distinction.

## Findings and changes driven by execution

- Image scanning found a fixed CRITICAL `brotli-libs` vulnerability,
  `CVE-2026-111497`. The Docker runtime stage now upgrades that package.
  Installed version was verified as `1.2.1-r0` in Compose and both kind app pods.
  The final Trivy image gate exited 0 with zero reported fixed HIGH/CRITICAL
  vulnerabilities and zero secret findings, using `--ignore-unfixed`. No CVE
  ignore was introduced. This is an application-image result, not a security
  endorsement of every monitoring image or of mutable upstream tags.
- Compose and kind had identical application JAR SHA-256 values; final image
  identities are preserved in the evidence. Different OCI index/config/manifest
  digest formats are retained as observed rather than equated.
- Alloy initially could not write its default storage directory as its runtime
  user; the disposable fixture now uses `/tmp/alloy`.
- The read-only, non-root kind proxy needed all NGINX temporary paths under
  `/tmp` and a writable group-owned volume. Those are fixture fixes.
- An initial cold POST exceeded the proxy's 8-second timeout even though its
  write completed later. The fixture permits 30 seconds and checks persisted
  rows before rerunning. This is a cold-start latency finding, not a production
  latency fix or an improved performance claim; steady-state k6 is separate.
- Docker Desktop's multi-platform index could not be imported wholesale into
  kind; the actual `linux/amd64` image was imported explicitly. The kind node
  image/digest came from the verified kind release's supported image list.
- Trivy's Java DB needed more disk space and time than the local tmpfs/default
  timeout allowed. The scan used workspace scratch space and a 15-minute limit;
  the CI image scan now also has that limit. Scanner setup failures were not
  counted as scan passes.

## Static and security gates

The current Python suite has **36 tests** (35 earlier tests plus the publication
scan boundary test). The complete static/Java gate was rerun with the restricted
PostgreSQL role through a loopback port-forward into this disposable kind cluster;
it exited 0 with six Java tests passed, none skipped and zero Checkstyle
violations. Its final status is recorded in the evidence. It validates six deployable
Terraform roots plus the RDS module/mock plan, Helm/YAML/Prometheus/workflows and
Java integration/Checkstyle. Backend-free validate/mock tests do not establish an
AWS plan.

**Publication remains blocked:** the normal source scanner exited 1 with three
CRITICAL `AWS-0104` findings, one per environment, for worker SG egress to
`0.0.0.0/0` on TCP/443. The proposed exception, expiry **2026-12-02**, is no
longer automatically used. The explicit comparison flag cannot approve it.
[Exact scope, intended destinations and removal procedure](architecture-decisions/008-bounded-https-egress.md)
are documented. The guard restricts ports/rule broadening, not destination
identity. No transient DNS-derived CIDRs or untested production network changes
were added to manufacture a green scan.

## AWS result and constraints

Follow-up identity preflight on 2026-11-04 still found no `portfolio-lab` profile.
No AWS plan was rerun or apply performed. The [pre-deployment review](aws-predeployment-review.md)
records resource intent, per-finding traces, cost assumptions and the current
**NOT READY FOR AWS APPLY** decision. Earlier runtime/scan results below retain
their original date/scope.

`aws sts get-caller-identity --profile portfolio-lab --region us-east-1` failed
because that named profile does not exist. Terraform initialization succeeded;
the real staging plan attempt exited 1 with `failed to get shared config profile,
portfolio-lab`. There is **no successful AWS plan, verified identity, permission
validation or AWS deployment evidence**. No apply was executed and no AWS
resources were created by this work. Without credentials, the account could not
be independently inspected for pre-existing resources or spend.

The [AWS validation constraints](validation/aws-validation-constraints.md) remain
binding: named profile only, us-east-1, hard total $20, local validation first,
review of actual resources/cost/duration/destroy before any apply, and same-day
cleanup with independent billable-resource checks. No cost estimate or affordable
plan is claimed while the real plan/identity is unavailable. Production design
was kept separate from these disposable local fixtures.

## Scope and cleanup

kind 0.33.0 ran Kubernetes v1.36.4 with two app replicas, a local PostgreSQL PVC
and local NGINX. It did not run Argo, AWS ALB, ESO, an enforcing VPC CNI,
metrics-server/HPA or AWS-backed storage. Compose dashboard Kubernetes panels
lack kube-state metrics. Alertmanager receipt was real, but no external
notification was sent. Alloy's trusted local Docker socket mount is not a
read-only Docker API authorization boundary. Legacy pinned monitoring versions
need their separate documented upgrade review.

The final evidence records teardown and independent local checks. Only the
named validation kind cluster, its fixture data, this Compose project and the
LocalStack/registry services created by this pass are removed. Existing user
cluster contexts are preserved; local image/build caches may remain.

For a CV now: **“Designed and locally validated a production-style AWS EKS
DevSecOps platform with Terraform and GitOps workflows; exercised Docker-based
persistence, monitoring, load testing and Kubernetes failure recovery.”**
Do not write “deployed production infrastructure on AWS.”
