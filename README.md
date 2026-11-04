# Production-Style EKS DevSecOps Platform

**Terraform • Kubernetes • Helm • Argo CD • GitHub Actions • PostgreSQL • Prometheus • Grafana • Security • Failure Testing**

**Production-style DevSecOps platform, locally validated. AWS deployment has not been executed.**

Target delivery architecture below is implemented in source; its AWS/OIDC/Argo
runtime path has not been executed.

```mermaid
flowchart LR
  Git[GitHub pull request] --> CI[Tests / IaC / Helm / security gates]
  CI --> Artifact[Scanned image archive]
  Artifact --> Release[Protected release + OIDC]
  Release --> ECR[Amazon ECR]
  Release --> PR[Draft GitOps promotion PR]
  PR --> Review[Review and merge]
  Review --> Argo[Argo CD]
  Argo --> EKS[Target Amazon EKS]
  EKS --> App[Java application]
  App -. optional private JDBC .-> RDS[Target RDS PostgreSQL]
```

## Validation Status

- Local container stack ✅
- 36 Python tests ✅
- 6 Java tests ✅
- Fresh DB migration ✅
- DB recovery without application restart ✅
- Terraform / Helm / YAML / Prometheus validation ✅
- k6 local benchmark ✅ — not production performance evidence
- Local Kubernetes failure testing ✅ — one non-200 during SIGKILL recovery
- Container vulnerability remediated and rescanned ✅
- AWS runtime deployment ⏳ **Not executed**
- Source/IaC security gate ❌ **Three unresolved AWS-0104 findings**

Runtime evidence: 2026-11-02; Python/static/security follow-up: 2026-11-04.
These are local results, not a successful hosted pipeline for this checkpoint.
[Measured results and test conditions](docs/container-validation.md).

A Java/PostgreSQL service and operational platform portfolio built around
Terraform, Helm, GitOps, CI security gates and observable failure recovery.
**AWS is intentionally deferred.** Current work is documentation, repository
hygiene and portfolio finalization: no AWS profile setup, login, live plan,
provisioning or cloud teardown is part of this phase.

See the [portfolio assessment and interview explanation](docs/portfolio-assessment.md),
[CV project entry](docs/cv-project-entry.md),
[dated local evidence](docs/container-validation.md), and
[local Git checkpoint](docs/git-checkpoint.md).

## Evidence and scope

### Implemented

The following capabilities exist in source; their presence does not establish
successful hosted CI, cloud deployment or live control enforcement.

| Area | Implementation |
|---|---|
| Infrastructure | Reused VPC/EKS/IRSA/EBS CSI modules; shared platform composition; isolated dev/staging/prod state; independent shared ECR |
| Networking | Public ALB subnets, private workers/DB, configurable NAT, private EKS endpoint; opt-in restricted public API; VPC CNI NetworkPolicy support |
| Application | Java 17/Spring Boot 4, homepage/status, actuator, Prometheus histograms; optional authenticated work-item API with Flyway/PostgreSQL |
| Delivery | Read-only GitHub PR CI; manually dispatched main-only release; SonarQube gate; Trivy source/image gates; OIDC ECR publish; Draft promotion PR |
| Kubernetes | Helm, rolling updates, startup/readiness/liveness, HPA, PDB, no pod token mount, non-root/read-only filesystem, optional traffic isolation |
| HTTPS/DNS | Configurable ALB ACM certificate/hostname; optional Terraform ACM/Route 53 root; ingress disabled until real inputs exist |
| Secrets | Optional RDS-managed master secret and separate restricted application secret; exact-secret IRSA/ESO; no password values in Terraform |
| Observability | Existing Prometheus/Grafana/Alertmanager/Loki; app rule source fixed; optional API-based Alloy collector for legacy Promtail migration |
| Operations | k6, incident runbooks, controlled failure scenarios, backups/PITR, state recovery and cost model |

Redis is intentionally deferred: this bounded demonstration API has no measured
cache, session or shared rate-limit requirement. [Decisions and trade-offs](docs/architecture-decisions/README.md).

### Locally validated

- Full Docker Compose app/PostgreSQL/NGINX/Prometheus/Alertmanager/Grafana/Loki/Alloy
  fixture, with published ports restricted to loopback.
- Empty PostgreSQL database → successful Flyway migration; restricted DB role;
  six Java HTTP/integration tests passed with none skipped.
- DB outage → readiness/API 503 while liveness remained 200; return restored
  the same 20 records **without restarting the application**.
- Local kind experiments covered SIGKILL, bad readiness, bad image, bounded CPU
  saturation/throttling and proxy 502/503 recovery. **One request did not return
  HTTP 200 before SIGKILL recovery** (1 of 589 observed requests); zero downtime
  is not claimed. HPA scaling, ALB and VPC CNI enforcement were not tested.
- Prometheus scraping/histograms, Grafana provisioning, Loki ingestion through
  Alloy, and a real alert received by Alertmanager. No external notification sent.
- LocalStack/registry image build, push, tag check and pull; this is not Amazon ECR.
- A CRITICAL container dependency finding was remediated, then the patched image
  was rescanned successfully on 2026-11-02. Zero reported fixed HIGH/CRITICAL
  vulnerabilities/secrets under that Trivy scope; `--ignore-unfixed` was used.
- The dated k6 **local benchmark** below; temporary fixture cleanup was verified.

[Sanitized runtime results](docs/validation/container-kind-results-2026-11-02.json)
preserve metrics, image identity, scope, raw-output hashes and cleanup checks.
The [earlier native-process checks](docs/production-validation.md) remain historical.

### Statically validated

- **36 Python contract/mutation tests**, including CI publication boundaries and
  checks that the unapproved egress exception is not loaded by the normal gate.
- **Terraform:** six deployable roots and the RDS module validated; one mocked
  RDS provider test. No successful live AWS plan follows from these checks.
- **Helm:** app dev/staging/prod and pinned monitoring/addon charts linted/rendered.
- **YAML/JSON/workflows:** unique-key parsing and actionlint; 60 platform source
  documents in the recorded full validation pass.
- **Prometheus:** 33 custom rules checked; capacity and NetworkPolicy models and
  negative cases checked. Model/syntax passes are not live networking evidence.
- **Source security:** the unfiltered gate reports three CRITICAL AWS-0104
  findings and remains blocked. It is not a clean security-gate pass.

The full local/static record is dated 2026-11-02; Python and source-security
checks were repeated on 2026-11-04. These dates are not hosted pipeline evidence.

### Designed for AWS

Terraform describes VPC/EKS/private workers, IAM/IRSA/EBS CSI, optional private
RDS and secret integration, remote state, shared ECR/OIDC and optional DNS/ACM.
GitHub release and Argo CD sources describe reviewed image promotion and GitOps
reconciliation. Cost, state migration and recovery procedures are documented.



[Architecture](docs/architecture.md), [decisions](docs/architecture-decisions/README.md),
[CI/CD design](docs/ci-cd-flow.md) and [GitOps design](docs/gitops-flow.md).
The original GitLab/Jenkins paths and independent [on-prem lab](onprem/README.md)
remain separate compatibility paths; their existence is not new runtime evidence.

### Not yet validated on AWS

No AWS infrastructure deployment, successful EKS deployment, AWS runtime/load
benchmark or AWS zero-downtime validation has been executed. Hosted OIDC release,
real ECR publication, Argo reconciliation, ALB/ACM/DNS, ESO synchronization,
VPC CNI traffic enforcement, HPA scaling, RDS restore/failover/rotation and regional
DR are unverified. SonarQube/Jenkins live execution is also unverified here.

Live AWS deployment stays deferred until a dedicated identity/profile exists,
least-privilege permissions (including cleanup) are verified, broad HTTPS egress
is remediated, and an ephemeral lab configuration is approved. A future run must
also meet the owner's $20 hard budget and receive separate authorization.
The [previous pre-deployment review](docs/aws-predeployment-review.md) is historical
analysis, not an active instruction to configure credentials or deploy anything.

## Repository map

```text
.github/workflows/          GitHub CI and protected release
app/                       Java service, migrations and HTTP/PostgreSQL tests
terraform/modules/         VPC, EKS, ECR, IAM, EBS CSI, platform, RDS, DNS
terraform/envs/             Thin dev/staging/prod roots with state-address moves
terraform/shared/          Account-level ECR/OIDC and optional DNS
terraform/bootstrap/state/ Versioned, KMS-encrypted remote-state bucket
helm/platform-app/         Workload chart; opt-in DB/ESO/ALB/NetworkPolicy
gitops/environments/       Canonical environment image/config values
gitops/argocd/             Argo Applications; opt-in addon examples
monitoring/                Prometheus rules, dashboards, Loki and Alloy
ci/                        Preserved GitLab and Jenkins alternatives
load-tests/                k6 arrival-rate workload
scripts/                   Strict acceptance gate, promotion and database helpers
tests/                     Boundary, mutation and scanner-gate tests
docs/                      Audit, architecture, deployment, operations and evidence
onprem/                    Separate Vagrant/Ansible Kubernetes lab
```

## Run locally without AWS

Prerequisites: JDK 17+ **including javac**, Maven 3.9+, and optionally Docker.

```bash
mvn -B -f app/pom.xml clean verify checkstyle:check
java -jar app/target/platform-app.jar --server.port=18080
# In another terminal:
curl -f http://127.0.0.1:18080/api/status
curl -f http://127.0.0.1:18080/actuator/health/readiness
```

The original Docker/LocalStack flows remain available:

```bash
make docker-web APP_PORT=18080
make localstack-ecr-smoke
make localstack-down
```

LocalStack registry mode tests image build/push/pull mechanics; it does not prove
AWS ECR, IAM, scanning, EKS or GitOps reconciliation.

To exercise real persistence locally:

```bash
export LOCAL_DB_PASSWORD="$(openssl rand -hex 24)"
export APP_API_TOKEN="$(openssl rand -hex 32)"
docker compose -f docker-compose.postgres.yml up -d --wait
export SPRING_PROFILES_ACTIVE=postgres
export DB_URL='jdbc:postgresql://127.0.0.1:15432/platform?currentSchema=platform&sslmode=disable'
export DB_USERNAME=platform_app DB_PASSWORD="$LOCAL_DB_PASSWORD"
java -jar app/target/platform-app.jar --server.port=18081
```

In another terminal with the same API token:

```bash
curl -f http://127.0.0.1:18081/api/work-items \
  -H "Authorization: Bearer $APP_API_TOKEN" \
  -H 'Content-Type: application/json' -d '{"title":"Restore drill"}'
curl -f http://127.0.0.1:18081/api/work-items \
  -H "Authorization: Bearer $APP_API_TOKEN"
```

Use `docker compose -f docker-compose.postgres.yml down` to stop the local DB.
Its volume persists until explicitly removed. The local image creates a DB
administrator; [AWS bootstrap](docs/deployment.md#database-and-secrets) creates a
separate restricted role instead.

## Local benchmark — 2026-11-02

**Local benchmark — not production performance evidence.**

Observed: 2,380 requests in a 55-second
run; **43.27 requests/s average**, aggregate HTTP duration **p95 11.74 ms**,
zero HTTP/payload errors and zero dropped iterations. The workload mixed
`/api/status` with authenticated `/api/work-items?limit=20` every fifth per-VU
iteration. Per-endpoint counts/latencies were not exported; the aggregate is
not a DB-only latency result or an exactly measured 80/20 split.

Conditions: k6 2.3.0 on the same laptop over loopback HTTP → NGINX → one
Spring Boot/Java 17 app → PostgreSQL 17 with 20 seeded rows; 10s ramp, 40s hold,
5s cooldown and configured peak 50 iterations/s; 5 preallocated VUs (at most 1
active VU observed). The full Compose monitoring/logging fixture was present.
App memory limit was 512 MiB, DB 256 MiB; no Compose app CPU quota was set.

The original pass observed 12 logical CPUs and approximately 8 GB available to
Docker Desktop/WSL2. Follow-up host inventory on **2026-11-04** identified an Intel
Core i5-10500H (6 cores/12 threads), Ubuntu 26.04 x86_64 on WSL2, and 7.64 GiB
WSL-visible memory. That detailed inventory was collected after a restart, not
captured in the original k6 artifact. This shared laptop run was not an isolated
capacity/soak test. The separate SIGKILL experiment observed one non-200 request;
zero benchmark errors do not imply zero downtime during faults.

See [results and raw-evidence hashes](docs/container-validation.md) and
[reproduction](validation/README.md). AWS execution is intentionally deferred.

## Validate the project

Install Terraform 1.15.3, Helm 3.16.2, kubectl, Python 3.12+, Maven and JDK 17.
The checksum lock installs Linux amd64 actionlint, promtool, k6 and Trivy:

```bash
python3 -m venv /tmp/platform-validation-venv
. /tmp/platform-validation-venv/bin/activate
python -m pip install -r requirements-validation.txt
./scripts/install-ci-tools.sh /tmp/platform-bin
export PATH="/tmp/platform-bin:$PATH"
make validate-platform
```

This strict gate fails on missing tools, parses YAML/JSON, validates all six
Terraform roots with isolated backend-free data directories, renders all
workload/monitoring environments and Alloy, checks rule syntax, tests capacity
and traffic contracts, runs Python negative tests, the on-prem static check and
Maven. It never applies Terraform or contacts a cluster. The original
`./scripts/validate.sh` remains a convenience runner with explicit skips.

For PostgreSQL HTTP/Flyway tests against the **throwaway local DB only**, set:

```bash
export PG_TEST_URL="$DB_URL" PG_TEST_USERNAME="$DB_USERNAME" PG_TEST_PASSWORD="$DB_PASSWORD"
mvn -B -f app/pom.xml verify
```

Without `PG_TEST_URL`, the three database tests are reported **skipped**. GitHub
CI always supplies its own PostgreSQL 17 service. [All checks and limitations](docs/production-validation.md).

## Security, limitations and sharing

The app uses a shared demo API token rather than customer identity/tenant roles.
Network isolation is optional and requires a tested enforcing CNI. Legacy
monitoring/Loki versions and public mutable base images need further maintenance.
This is an operational portfolio foundation, not a production assurance claim.

**Unresolved:** AWS-0104 in dev/staging/prod points to the same worker SG rule,
`0.0.0.0/0` TCP/443. The normal scanner does not use the proposed exception and
continues to block image publication/release. Deferring AWS does not close or
suppress those findings. **AWS deployment pending because unrestricted worker
HTTPS egress has not yet been replaced with validated restricted/private egress
paths.** [Finding traces and remediation](docs/aws-predeployment-review.md#4-aws-0104-all-three-findings-traced).

The historical Grafana credential was classified as a **decommissioned local
credential** after checking accessible runtime, persistent storage, endpoints
and deployment automation. All 14 local Git refs were rewritten: the obsolete
Secret manifest was removed and the documentation copy redacted. The dedicated
plaintext/encoded regression check found **zero occurrences** afterward; the
generic history secret scan is recorded separately in the cleanup evidence.
This is bounded local evidence, not proof of revocation on unknown systems.
Private recovery bundles retain the old history outside this repository.
Earlier dated audits describe the state before cleanup and remain unchanged.
[History cleanup and security handoff](docs/security-publication-handoff.md), [security review](docs/security.md)
and [finalization audit](docs/portfolio-assessment.md#repository-hygiene).

Only sanitized result records belong in Git. Keep credentials, kubeconfig, state,
plans, raw reports, JARs, tool binaries and fixture data ignored. Historical
[screenshots](screenshots/README.md) retain their original scope and are not AWS
proof. Review them manually for sensitive content before sharing.

## Operational references

[Local validation harness](validation/README.md) · [Monitoring](docs/monitoring.md) ·
[Failure scenarios](docs/failure-scenarios.md) · [Runbooks](docs/runbooks.md) ·
[Cost awareness](COST.md) · [Disaster-recovery design](docs/disaster-recovery.md).

Cloud deployment/recovery documents are future design references. AWS restore,
production rollback, achieved RPO/RTO and cost savings are not claimed.
