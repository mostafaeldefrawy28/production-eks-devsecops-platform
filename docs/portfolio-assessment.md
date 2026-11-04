# Final portfolio assessment — 2026-11-04

**Production-style DevSecOps platform, locally validated. AWS deployment has not been executed.**

This is a substantial operational portfolio project with reproducible local
runtime evidence and static source checks. It is not an AWS production deployment
or a production-readiness certification. AWS execution is **intentionally
deferred**; profile setup/login, live plans, apply/destroy and AWS resource
creation are outside current work. No new platform features were added during
finalization, and no remote publication was performed. The later owner-authorized local
checkpoint is described in [Git checkpoint](git-checkpoint.md).

## Evidence preserved

The [local runtime report](container-validation.md) and
[2026-11-02 sanitized result](validation/container-kind-results-2026-11-02.json)
remain the authority for executed behavior. Existing historical JSON records
were preserved byte-for-byte; raw local outputs remain ignored under `reports/`.
A [finalization audit](validation/portfolio-finalization-2026-11-04.json) records
current source hygiene and evidence preservation, not new AWS evidence.

| Evidence class | Verified result | Boundary |
|---|---|---|
| Docker runtime | Full eight-service local Compose fixture plus LocalStack/registry lifecycle | Local loopback and emulated image registry; not AWS/ECR |
| PostgreSQL | Fresh database migration; role lacks superuser/createdb/createrole powers; 20 records retained through outage | Local PostgreSQL 17/Flyway, not RDS |
| DB recovery | Readiness/API 503 while liveness stayed 200; return restored service without app restart | Started application losing/recovering its dependency; not PITR/failover |
| Java | 6 HTTP/integration tests passed, none skipped; zero Checkstyle violations | Recorded 2026-11-02 with a real restricted local DB role |
| Python | 36 contract/mutation tests passed, including publication-gate boundaries | Source/mock checks; not hosted runner, packet or AWS API evidence |
| IaC | Six Terraform roots and RDS module validated; one mocked RDS plan test | Static/provider mock; no successful real AWS plan |
| Charts/config | Helm lint/render, YAML/JSON/workflows, Prometheus rules, policy/capacity models | Recorded full pass: 60 platform source documents and 33 custom rules; not cloud enforcement |
| Local Kubernetes | SIGKILL, invalid readiness/image, bounded CPU saturation/throttling, no-backend 502/recovery | kind v1.36.4; no enforcing VPC CNI, Argo, HPA or ALB test |
| SIGKILL sampling | One request did not return HTTP 200 before recovery, out of 589 observed requests | **No zero-downtime claim** |
| Local observability | Scrapes/histograms, Grafana provisioning, Loki ingestion via Alloy, Alertmanager receipt | No external alert delivery; Kubernetes panels lack kube-state series in Compose |
| Container security | CRITICAL brotli-libs finding remediated; successful patched-image rescan | Dated app-image scan, fixed HIGH/CRITICAL scope with `--ignore-unfixed`; not every monitoring image |
| Cleanup | Owned Compose/kind/LocalStack containers and fixture data removed; independent local checks | No AWS account cleanup or absence-of-spend assertion |

## Architecture and operational assessment

| Area | Assessment grounded in this repository | Remaining limitation |
|---|---|---|
| Architecture quality | Shared Terraform composition, explicit state-address moves, isolated environment roots and optional services make ownership/trade-offs reviewable; app/chart/DB integration ran locally | State moves and cloud resource compatibility have not been exercised against AWS; demo token is not tenant identity |
| CI/CD maturity | Read-only PR validation, pinned actions/tools, PostgreSQL tests, source/image gates, scanned-artifact handoff and protected OIDC release/promotion are authored; boundary negatives passed locally | This local checkpoint has no verified hosted release/OIDC/Sonar runtime; branch/environment protections need external verification; source gate is red |
| GitOps maturity | Canonical environment values, Argo sources, rule inclusion and reviewed promotion/revert procedures exist | New AWS-targeted Argo reconciliation/rollback untested; local fault rollbacks were imperative; canonical repo/bootstrap placeholders remain |
| Security controls | Non-root/read-only workload, capability/token restrictions, bounded resources, restricted DB role, auth negatives, secret references and vulnerability remediation have local/source evidence | Three public-egress findings, optional/unverified CNI isolation, historical credential exposure, legacy monitoring versions and mutable base tags remain |
| Database resilience | Fresh Flyway initialization, authorized/unauthorized API behavior, persistence and recovery without restarting an already running app were exercised | Schema owner performs migrations/runtime access; separate migration/runtime roles, RDS TLS/rotation/PITR/failover remain future work |
| Observability | Real local metrics, logs, dashboard provisioning and an evaluated alert received by Alertmanager demonstrate an end-to-end local path | No external paging delivery, production retention/deletion proof, EKS target health or validated full Kubernetes dashboard |
| Failure testing | Several injected local failures have explicit symptoms, recovery and retained-data checks; crash errors are reported honestly | No HA/SLO, HPA/node autoscaling, AWS ALB failure behavior, node/disk-loss or regional resilience claim |
| Documentation | Dated machine-readable evidence, reproducible fixtures, ADRs, runbooks, historical labels and clear current/future scope support review | Screenshots/PDFs need manual sensitive-content review; the local checkpoint does not close credential-history/publication gates |
| Cost awareness | Optional services, documented cost drivers, cleanup pitfalls and the owner's $20 future-lab constraint show cost reasoning | Prior price arithmetic is illustrative, not an actual bill, measured savings or an approved complete lab estimate |
| Disaster recovery | Backup/state ownership, restore sequence, compatibility and rollback responsibilities are documented | No RDS restore, state recovery, cross-account/region rehearsal or achieved RPO/RTO; DB reconnect recovery is not disaster recovery |

The strongest story is operational evidence: a real dependency outage and
recovery, a detected/remediated image vulnerability, controlled Kubernetes
failures and a fail-closed source gate. Breadth in the design does not substitute
for unexecuted runtime checks. No additional tools/services are needed to tell
this story accurately.

## Local benchmark — not production performance evidence

The 2026-11-02 k6 run issued **2,380 requests**, achieved **43.27 requests/second**
average and **11.74 ms aggregate p95**, with zero HTTP/payload errors and zero
dropped iterations. Duration was 55 seconds: ramp 10s, hold 40s, cooldown 5s,
configured peak 50 iterations/s. Five VUs were preallocated; the summary observed
at most one active VU. Results apply only to this local read workload.

The generator ran on the same laptop over loopback HTTP through NGINX to one
app and PostgreSQL 17 with 20 seeded rows, alongside the Compose monitoring/log
fixture. Every fifth per-VU iteration selected authenticated
`/api/work-items?limit=20`; others selected `/api/status`. Exact endpoint counts
and per-endpoint p95 were not exported. Do not call the aggregate a DB-only
benchmark or assume the measured request split was exactly 80/20.

Original observations recorded 12 logical CPUs and roughly 8 GB Docker VM
memory; app/DB memory limits were 512/256 MiB with no app CPU quota. Follow-up
inventory on 2026-11-04 identified Intel i5-10500H, 6 cores/12 threads, Ubuntu
26.04 x86_64/WSL2 and 7.64 GiB WSL-visible memory. Those detailed fields were
collected after a restart, not in the original benchmark artifact. Competing
host load was not isolated. No AWS load, write-capacity, soak, latency SLO or
production throughput claim follows. The separate crash test's non-200 result
remains part of the evidence despite zero benchmark errors.

## AWS design and intentionally deferred validation

AWS VPC/EKS/RDS/IRSA/EBS CSI, Secrets Manager/ESO, optional ALB/ACM/DNS, remote
state and OIDC/GitOps delivery remain **designed/implemented in source**. No AWS
production deployment, successful EKS deployment, AWS runtime/load test or AWS
zero-downtime validation has occurred. The historical failed identity/plan
attempts are not deployment evidence. They are not being retried in this phase.

The three CRITICAL AWS-0104 findings are **unresolved for live AWS deployment**.
All trace to worker SG `egress_https` in `terraform/modules/eks/main.tf:43–50`,
allowing arbitrary IPv4 on TCP/443. The normal scanner does not load the proposal
and remains blocked. Its 2026-12-02 expiry is not an AWS rule-removal mechanism.
[Per-environment traces](validation/aws-0104-review-2026-11-04.json) and
[historical remediation analysis](aws-predeployment-review.md) remain available.
No new ignore, severity filtering, guard bypass or broadening was introduced.

Future AWS execution requires all four gates:

1. A dedicated approved identity/profile exists.
2. Effective least-privilege provisioning and deletion permissions are verified.
3. Broad public HTTPS egress is replaced with validated private/restricted paths.
4. A disposable lab configuration, budget, scope and cleanup procedure are approved.

Any future cloud work also requires separate explicit authorization. None is an
instruction to configure a profile or execute cloud commands now.

## Repository hygiene

The review considered Git-tracked current files plus non-ignored untracked source,
not ignored local credentials/reports. A separate Trivy secret-only scan of a
publication snapshot reported zero matches; the audit records the final file
count and exit status. The unfiltered normal source gate separately reports the
three AWS-0104 findings. Scanner zeroes are bounded observations, not proof that
no secret can exist.

No candidate Terraform state/plan, real tfvars, kubeconfig, private key, JAR,
archive or executable binary was found in the proposed source checkpoint.
Existing runtime JARs, rendered files, downloaded tools, raw scans/logs, local
checkpoint archives and evidence scratch space stay ignored. Source scripts,
checksum lockfiles, public version pins such as `onprem/versions.env`, sanitized
JSON and intentionally public `.example` inputs belong in the source review.
Existing historical PNG/PDF evidence is retained, not treated as an executable
binary or new AWS proof. Twelve tracked files in the separate personal workspace
were left unchanged; they are not new checkpoint additions and require their
own publication/privacy review before active sharing.

**Historical exposure remains open:** the owner reported unknown or potentially
active use of the old Grafana credential. The available reachable history was
scanned across all local refs and commit/tag content. Before this checkpoint it
contained 21 commits and 482 unique blobs. A private exact match of the decoded
password and encoded form found two historical copies: the Secret manifest and
an old `docs/security.md`. The generic scanner returned zero, which therefore
cannot establish clean history. Values were not printed or recorded in the
sanitized audit.

No active Grafana instance could be reached locally; no password was rotated or
verified, no history was rewritten and no remote was changed. The
[security handoff](security-publication-handoff.md) puts verified rotation before
cleanup/publication. The current source scan found zero generic secret findings
and no known old-value occurrences in 341 source candidates. Unreachable/reflog-only
objects, remote hidden/cached/fork copies, screenshot/PDF OCR, private service
credentials and publication rights are outside that result. Read-only remote
branch inspection confirmed the advertised GitLab branch objects were already
available locally. Keep these boundaries visible.

The local checkpoint is authorized independently; public sharing remains blocked
by credential/privacy gates. AWS-0104 still blocks cloud release. No AWS operation,
new platform feature or claim of successful cloud deployment was introduced.

## Concise technical interview explanation

> I built a production-style DevSecOps platform and validated it locally with
> Docker, PostgreSQL and Kubernetes. I verified fresh Flyway migrations, metrics,
> logs and alerts, and demonstrated database recovery without restarting the app.
> I tested pod crashes, bad readiness and images, CPU throttling and proxy failures;
> one request failed to return 200 during crash recovery, so I do not claim zero
> downtime. I also fixed a critical container vulnerability and rescanned it.
> Terraform, Helm, GitOps and OIDC workflows are implemented and statically checked.
> AWS deployment and hosted release execution remain pending; public-egress
> findings are documented and still block the release gate.

## Strongest truthful CV bullets

- Designed an AWS EKS-targeted DevSecOps platform with Terraform, Helm, Argo CD
  and GitHub Actions configuration, including OIDC-based release workflows;
  validated the platform locally while deferring AWS deployment.
- Built reproducible Docker and Kubernetes validation fixtures; passed 36 Python
  contract/mutation tests and 6 Java HTTP/integration tests, plus Terraform,
  Helm, YAML and Prometheus validation.
- Implemented PostgreSQL persistence with Flyway and a restricted database role;
  verified fresh-schema migration and recovery from a database outage without
  restarting the application or losing the 20 seeded validation records.
- Validated local Kubernetes failure recovery and observability through injected
  crash/readiness/image/CPU/proxy faults, Prometheus metrics, Grafana provisioning,
  Alloy/Loki ingestion and Alertmanager receipt, recording transient crash errors.
- Remediated a CRITICAL container dependency vulnerability and verified the
  patched application image with a successful Trivy rescan without CVE ignores.

Optional benchmark detail for a project page rather than an implied production
capacity claim: **“Measured a 55-second local mixed-read benchmark: 2,380 requests,
43.27 req/s average, 11.74 ms aggregate p95 and zero HTTP errors.”** Keep the
conditions/link above beside any use of these numbers.

Do not add deployed AWS/EKS, AWS performance, zero downtime, achieved HA/RPO/RTO,
real OIDC/Argo delivery, tenant isolation or cost-improvement claims. The source
and evidence do not establish them. [Git checkpoint recommendation](git-checkpoint.md).

## Security follow-up and CV handoff

The [publication handoff](security-publication-handoff.md) records a full available
history scan and two known historical copies. Its credential-aware result takes
precedence over a generic scanner zero. Rotation remains unverified, so history
cleanup and publication are pending. A logical local checkpoint is a separate,
owner-authorized action; it does not make the public-sharing condition true.
[Ready-to-use CV project entry](cv-project-entry.md) includes the 42-test total
without changing test scope or adding AWS runtime claims.

## 25-minute technical interview route

| Time | Topic and evidence to defend |
|---|---|
| 2 min | State the local/static scope and deferred AWS deployment; show the README validation status |
| 4 min | Explain Terraform ownership/state moves, optional services, private networking and Helm boundaries |
| 4 min | Walk through CI gate ordering, artifact handoff, OIDC design and reviewed GitOps promotion; distinguish source from hosted execution |
| 4 min | Show Flyway/restricted-role behavior, dependency-aware readiness and the no-restart database recovery result |
| 4 min | Explain crash/readiness/image/CPU/proxy injections; include the one non-200 request and rollback limits |
| 3 min | Trace a local request through metrics/logs/dashboard and Alertmanager receipt; identify missing external paging/retention proof |
| 4 min | Discuss credential rotation before history cleanup, unresolved egress, cost/DR assumptions and what must precede any AWS run |

A useful security explanation is: “The scan identified unrestricted worker
TCP/443 egress. I kept AWS deployment pending, left the finding visible and
documented private endpoint/artifact paths instead of suppressing it. Those
controls still require validation.”
