# Production upgrade validation

> Current portfolio status: locally validated, with AWS deployment intentionally
> deferred. This earlier pass remains historical; see [current assessment](portfolio-assessment.md).

> Earlier native-process validation pass. The later [Docker/kind validation pass](container-validation.md)
> supersedes the Docker-unavailable, load-test and scanner-status statements below.
> The proposed HTTPS exception is now comparison-only; the normal source gate
> reports three CRITICAL AWS-0104 findings and blocks publication. AWS plan was
> attempted later but failed because `portfolio-lab` is missing; no apply ran.

Date: 2026-11-02 (Africa/Cairo). This file reports actual checks, not a deployed
production platform. Raw temporary outputs are under `/tmp/platform-*.log` and
ignored `reports/` in this working environment; they are not portable evidence
links. Sanitized results below remain source-controlled.

## Observed checks

Final local results are recorded after completion below. Baseline differences are
in [the audit](production-upgrade-audit.md). Mocked Terraform provider plans and
source contract tests do not call AWS and are not live service evidence.

| Check actually run | Result / scope |
|---|---|
| Strict `validate-platform.sh` | Exit 0; isolated backend-free validation, no AWS resource operations |
| Terraform | All six deployable roots valid; RDS module also valid, one provider-mocked plan test passed (six security/recovery assertions) |
| YAML/JSON and GitHub workflows | Final parser pass: 49 platform YAML/JSON source files; actionlint passed; duplicate YAML keys rejected |
| Helm | Workload lint/render dev/staging/prod; pinned Prometheus/Loki all environments; Alloy, ESO and metrics-server rendered; resource mappings parsed |
| Monitoring | 33 Prometheus rules passed promtool syntax; dashboard kustomize; traffic contracts/capacity checks and mutation tests passed |
| Python | 35 tests passed, including existing GitLab/Jenkins gate contracts, workload/secret/ALB negatives and HTTPS exception mutations |
| Java | Six HTTP/integration tests passed, none skipped, zero Checkstyle violations; Boot 4.0.9 on Corretto JDK 17.0.21 with real local PostgreSQL 17.11/Flyway |
| Restricted database bootstrap | Actual bootstrap SQL executed locally; application role verified non-superuser/no DB or role creation powers; all six Java tests rerun against that restricted role |
| Stateless packaged runtime | Homepage/status/readiness/liveness/Prometheus each returned 200 |
| DB outage/recovery | Actual local PG stop: readiness 503, liveness 200, API 503; restart restored readiness/API 200 with the same Java PID and identical four fixture records |
| k6 local read smoke | 72 requests, 4.1784 achieved RPS, p95 7.623ms, 0% HTTP/payload errors, zero dropped iterations; all example thresholds passed |
| Source security scan | Zero reported fixed HIGH/CRITICAL dependency findings and secrets after dependency upgrade; zero reported IaC findings **with the explicit scoped HTTPS egress exception** |
| On-prem | Existing static validation passed; no VMs or cluster resources changed |
| Review hygiene | `git diff --check` passed; new documentation file links resolved; no push/apply performed |

The k6 run targeted loopback on the same machine with a 5 requests/s arrival
peak and configured 5s ramp, 10s hold and 3s cooldown. It is a short smoke test,
not an EKS/ALB/write-throughput or production-capacity measurement. Fixture count
is only a local recovery comparison. A sanitized machine-readable
[result record](validation/local-results-2026-11-02.json) preserves these facts.

**Security scope:** Trivy 0.76.1 scans dependencies, secrets and IaC at HIGH/CRITICAL
with `--ignore-unfixed`. Unfiltered scanning reports three AWS-0104 findings
(one per environment) for public TCP/443 node egress. The proposed exception is
path-scoped, expires 2026-12-02, and is preceded by the HCL guard/negative tests.
No CVE or secret was suppressed. The source scan does not replace the unavailable
container scan or an audit of Git history/runtime credentials.


## Reproduce validation

Prerequisites: JDK 17 with javac, Maven 3.9.9+, Terraform 1.15.3, Helm 3.16.2,
kubectl, Python 3.12+ and network access to upstream tool/provider/chart registries.
The checked-in checksum lock installs Linux amd64 tools. On other architectures,
install matching verified upstream binaries instead of running that installer.

```bash
python3 -m venv /tmp/platform-validation-venv
. /tmp/platform-validation-venv/bin/activate
python -m pip install -r requirements-validation.txt
./scripts/install-ci-tools.sh /tmp/platform-bin
export PATH="/tmp/platform-bin:$PATH"
./scripts/validate-platform.sh
./scripts/scan-source.sh
```

The strict gate validates six deployable Terraform roots and a provider-mocked
RDS module plan test, all three workload/monitoring environments, optional addon
charts, YAML/JSON, workflow syntax, rule syntax, source policies/capacity,
negative Python tests, on-prem static checks and Maven. It uses isolated
backend-free Terraform data paths and readonly provider locks. An optional
`PLATFORM_TF_PLUGIN_CACHE_DIR` can reuse a private plugin cache between runs.

For real database HTTP/Flyway tests, create a throwaway local database as in the
[README](../README.md), then supply its URL and credentials. Never target a
production database: tests require the bootstrapped schema and insert fixture rows.

```bash
export PG_TEST_URL='jdbc:postgresql://127.0.0.1:15432/platform?currentSchema=platform&sslmode=disable'
export PG_TEST_USERNAME=platform_app PG_TEST_PASSWORD="$LOCAL_DB_PASSWORD"
mvn -B -f app/pom.xml clean verify checkstyle:check
# The strict gate also passes these environment variables into Maven.
```

With no `PG_TEST_URL`, database tests explicitly skip. GitHub CI supplies a
PostgreSQL 17 service, so its acceptance path does not skip them.

Docker-dependent checks, requiring a working daemon:

```bash
docker build -t platform-app:review app
trivy image --exit-code 1 --severity HIGH,CRITICAL --ignore-unfixed platform-app:review
make localstack-ecr-smoke
```

Measured load smoke, with an already running local PostgreSQL-profile application:

```bash
mkdir -p reports
BASE_URL=http://127.0.0.1:18081 RATE=5 RAMP_DURATION=5s HOLD_DURATION=10s \
  COOLDOWN_DURATION=3s k6 run --summary-export reports/k6-summary.json load-tests/platform.js
```

Pass `API_TOKEN` through a secured shell environment to include database reads.
These are short local checks, not production throughput tests. The
[methodology](../load-tests/README.md) explains metrics and sampling limits.

## Not executed here

No AWS plan/apply or migration, EKS deployment, GitHub hosted workflow run,
protected-environment/OIDC release, ECR publication, Draft PR creation, SonarQube
Quality Gate, ALB/ACM/DNS validation, ESO synchronization/rotation, CNI traffic
probe, delivered alert, Alloy cutover, RDS PITR/failover or regional DR was
executed. No production performance claim follows from a local k6 smoke.
Docker Desktop is not integrated with this WSL distro; the container build,
container vulnerability scan and LocalStack lifecycle were unavailable here.

## Publication checks

Review `git diff --check`, the file manifest and scanner result, plus the
[temporary network exception](architecture-decisions/008-bounded-https-egress.md).
Select the canonical Git repo in Argo before enabling GitHub promotion. Protect
main/environments and configure actual owned DNS/ACM/secret inputs. Keep historical
screenshots/phase documents labeled with their original scope. No change in this
working session was pushed to GitHub or applied to AWS.
