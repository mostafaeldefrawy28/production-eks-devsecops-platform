# Production upgrade report

Implementation date: 2026-11-02. All changes are local for review. No GitHub push,
cloud provisioning or external release was performed. Results and evidence
boundaries are in the [current Docker/kind validation](container-validation.md)
and the [earlier native-process pass](production-validation.md).

The [AWS pre-deployment review](aws-predeployment-review.md) dated 2026-11-04
preserves this baseline and records current identity/security/cost blockers.
No AWS deployment is established by that follow-up.

Current finalization status: **Production-style DevSecOps platform, locally
validated. AWS deployment has not been executed.** AWS is intentionally deferred;
see the [final portfolio assessment](portfolio-assessment.md) and
[checkpoint recommendation](git-checkpoint.md). Earlier implementation/review
facts below retain their original scope.

## 1. Original architecture

Spring Boot 3.5/Java 17 → hardened Docker → shared ECR; GitLab/Jenkins CI →
Helm/Argo CD → EKS. Terraform supplied VPC/EKS/ALB IRSA/EBS CSI in three duplicated
roots. Existing monitoring used Prometheus/Grafana/Alertmanager and legacy
Loki/Promtail, with HPA/PDB/RBAC and monitoring policies. LocalStack and an
independent on-prem HA lab already existed. [Audit](production-upgrade-audit.md).

## 2. Problems found

No GitHub workflow or meaningful persistence; repeated Terraform composition;
public EKS API defaults without CIDR input; fake ALB certificate/domain defaults;
unused generated demo Secret; no startup probe/dependency-aware readiness;
missing HTTP histogram buckets; app alert file absent from Argo sources;
incorrect counter treatment of OOM reason; no app traffic policy; monitoring
Pod Security baseline incompatible with host collectors; old dependency CVEs;
Jenkins token-bearing push URL/direct branch promotion; tagged-image expiry could remove an active rollback artifact; absent consolidated
runbooks, recovery/cost/load methodology and ADRs. The old Kubernetes 1.33 example
was already in EKS extended support on the audit date.

## 3. Changes made

Extended existing sources instead of replacing the repository. Added optional
work-item create/get/list through PostgreSQL/Flyway with shared API-token auth and
bounded queries. Upgraded Boot to 4.0.9 after a real scan, preserving Java 17 and
the original stateless API. Added strict reproducible checks and boundary tests.
Consolidated Terraform with moved addresses and optional RDS/ESO IRSA/DNS, state
bootstrap and OIDC ECR publishing. ECR automatic expiry now removes only untagged images; tagged deployment/rollback cleanup requires a reviewed inventory. Added an operable GitHub/GitOps path and
operational documentation. Existing LocalStack, GitLab, Jenkins, on-prem lab,
capacity profiles and historical evidence remain available.

## 4. Final architecture

GitHub → read-only validation/test/scan → protected manual release + Sonar gate →
OIDC ECR publication of the scanned archive → Draft image-values PR → reviewed
merge → Argo CD → EKS → application. Optional ALB/ACM/Route 53 expose HTTPS;
optional private RDS supplies persistence and Secrets Manager/ESO supplies
restricted credentials. Prometheus/Grafana/Alertmanager monitor the platform;
legacy Loki receives logs, with an opt-in Alloy collector migration.
[Three source diagrams](architecture.md).

## 5–6. Files added and modified

The exact file manifest below is generated from the final local diff, including
untracked source additions. No generated jar/state/kubeconfig/token is part of
the change. The old Prometheus rule filename becomes a compatibility symlink to
the canonical rule directory; this is intentional, not lost alert content.

## 7. Security improvements

Short-lived OIDC and repository-only ECR rights; exact environment subjects;
protected publish job permissions; pinned action SHAs/tool checksums; no token
in Git push URLs; no app Kubernetes token/RBAC by default; restricted app Pod
Security; actual TLS inputs; public actuator deny rule; private DB, SSL verification,
RDS-managed master credentials and exact-application-secret ESO access. State uses
KMS, versioning and lockfiles. Dependency findings were fixed without CVE ignores.

The normal source gate now blocks publication on three CRITICAL public TCP/443
node-egress findings. The **proposed** path-scoped exception expires 2026-12-02
and is comparison-only; it is not automatically applied. Parsed-HCL guards and
negative tests bound ports/rules, not destination identity. Review/close this
unapproved exception before publication. [Threat surface](security.md), [exception decision](architecture-decisions/008-bounded-https-egress.md).

## 8. Reliability improvements

Startup grace, graceful shutdown/termination budget, rollout deadline, preserved
PDB/HPA/probes/resources, preferred production spreading, optional app traffic
isolation, dependency-aware readiness independent of liveness, bounded database
pools and queries, RDS backups/deletion protection/final snapshots, state-address
migration instructions and concrete Git rollback/restore procedures.

## 9. CI/CD improvements

All-environment validation, real disposable PostgreSQL tests in GitHub CI,
fail-closed Sonar on release, filesystem/image scans before publication, archive
hash handoff, immutable unique tags, main-only dispatch, protected environments,
OIDC, fresh review branches and Draft PRs. Legacy Jenkins defaults promotion off
and proposes a branch without embedding credentials. Existing GitLab gate tests
remain intact. Required environment/branch policy is an operator setup step.

## 10. Observability improvements

Exported HTTP histograms with a runtime test, namespace-scoped p95/error alerts,
no-ready-replica coverage, corrected OOM alert semantics and explicit app-rule
GitOps source. Preserved dashboards and capacity/policy checks. Added API-based
Alloy values, a pinned opt-in Argo example, policy paths and cutover/rollback
instructions. k6 measures actual latency/errors/RPS without manufactured numbers.

## 11. Remaining limitations

- AWS plan/apply/state migration, OIDC release/PR execution, EKS addon compatibility,
  ALB/ACM/DNS, ESO refresh, CNI enforcement, alert delivery and restore drills need
  actual account/cluster evidence. Validation does not establish these.
- The later Docker pass built/scanned the patched image, ran the full local
  observability/DB stack, LocalStack registry smoke, k6 and kind faults. These
  are local runtime evidence, not AWS/GitHub hosted CI evidence. Sonar
  server/token remain unconfigured. The real AWS plan failed because the
  `portfolio-lab` profile is missing; no apply ran.
- Shared API token is demonstration auth, not customer identity/tenant isolation.
  No Redis, distributed cache/rate limiter, authentication service or billing.
- Legacy monitoring/Loki charts and Promtail remain on the compatibility path.
  Alloy cutover and Loki storage/retention modernization require staged testing.
- HPA does not add nodes. Optional collectors increase capacity beyond historical
  profiles; DB connections need an HPA/surge-aware budget.
- Single-region backups/state and PVC monitoring have no configured cross-account
  DR. RPO/RTO examples are assumptions, not achieved service objectives.
- The unapproved public HTTPS egress proposal does not pass the normal gate; close it
  with verified endpoint/proxy/image-mirroring design, not an untested network cut.
- Legacy GitLab/Jenkins still need their own credential/protection administration;
  Argo default project/creator-admin bootstrap are single-platform boundaries.

## 12. Deferred work and current finalization

Current work is evidence preservation, documentation and a reviewed local Git
checkpoint. No new platform technology, AWS profile/login, live plan, apply or
destroy is part of this phase. The [portfolio assessment](portfolio-assessment.md)
records limitations rather than treating cloud deployment as the next required
step for the local-evidence portfolio.

A later separately authorized AWS phase would require a dedicated identity,
verified least-privilege access, remediated public HTTPS egress and an approved
budgeted disposable lab. RDS restore/rotation, private-node/ALB paths, CNI probes,
OIDC release and Argo rollback remain unexecuted. Monitoring maintenance, identity
and recovery extensions follow real requirements rather than extra portfolio
features. Production defaults remain unchanged.

## 13. Exact validation commands

See [validation setup and commands](production-validation.md#reproduce-validation)
for prerequisite versions and the complete AWS-free gate, scanner, database tests,
Docker/image checks and measured k6 invocation. The gate fails on missing tools;
unavailable runtime checks are called out individually rather than called passes.

## 14. Interview explanation

Use the [concise interview explanation and truthful CV bullets](portfolio-assessment.md#concise-technical-interview-explanation).
They separate executed Docker/PostgreSQL/kind behavior from static checks and
AWS-targeted design. The local SIGKILL experiment had one non-200 request; the
k6 number is an aggregate local mixed-read result. AWS deployment and hosted
release/GitOps execution remain pending. No zero-downtime or production capacity
claim is made.

## Exact source-file manifest

This is the source inventory captured immediately before the owner-authorized
logical checkpoint, not a claim that files remain uncommitted afterward. Earlier
implementation/review no-commit statements retain their original stage. See the
[checkpoint](git-checkpoint.md) and [security handoff](security-publication-handoff.md).

104 added files; 57 modified/type-changed files. No files deleted.

### Added

- `.github/dependabot.yml`
- `.github/workflows/ci.yml`
- `.github/workflows/release.yml`
- `COST.md`
- `app/src/main/java/com/example/platform/DatabaseErrors.java`
- `app/src/main/java/com/example/platform/WorkItemAuthentication.java`
- `app/src/main/java/com/example/platform/WorkItemController.java`
- `app/src/main/resources/application-postgres.yml`
- `app/src/main/resources/db/migration/V1__work_items.sql`
- `app/src/test/java/com/example/platform/PostgresWorkItemTests.java`
- `docker-compose.postgres.yml`
- `docker-compose.validation.yml`
- `docs/architecture-decisions/001-eks-and-terraform.md`
- `docs/architecture-decisions/002-reviewed-gitops.md`
- `docs/architecture-decisions/003-rds-and-secrets.md`
- `docs/architecture-decisions/004-no-redis-yet.md`
- `docs/architecture-decisions/005-metrics-and-logs.md`
- `docs/architecture-decisions/006-alb-acm-dns.md`
- `docs/architecture-decisions/007-security-driven-runtime-update.md`
- `docs/architecture-decisions/008-bounded-https-egress.md`
- `docs/architecture-decisions/README.md`
- `docs/aws-predeployment-review.md`
- `docs/container-validation.md`
- `docs/cv-project-entry.md`
- `docs/deployment.md`
- `docs/disaster-recovery.md`
- `docs/failure-scenarios.md`
- `docs/git-checkpoint.md`
- `docs/portfolio-assessment.md`
- `docs/production-upgrade-audit.md`
- `docs/production-upgrade-report.md`
- `docs/production-validation.md`
- `docs/runbooks.md`
- `docs/security-publication-handoff.md`
- `docs/validation/aws-0104-review-2026-11-04.json`
- `docs/validation/aws-predeployment-status-2026-11-04.json`
- `docs/validation/aws-validation-constraints.md`
- `docs/validation/container-kind-results-2026-11-02.json`
- `docs/validation/git-checkpoint-files-2026-11-04.json`
- `docs/validation/local-results-2026-11-02.json`
- `docs/validation/portfolio-finalization-2026-11-04.json`
- `docs/validation/security-git-hygiene-2026-11-04.json`
- `gitops/argocd/alloy.yaml.example`
- `gitops/argocd/external-secrets.yaml.example`
- `gitops/argocd/metrics-server.yaml`
- `helm/platform-app/templates/database-secret.yaml`
- `helm/platform-app/templates/networkpolicy.yaml`
- `helm/platform-app/values-postgres.yaml.example`
- `load-tests/README.md`
- `load-tests/platform.js`
- `monitoring/alloy/disable-promtail.yaml`
- `monitoring/alloy/values.yaml`
- `monitoring/rules/kustomization.yaml`
- `monitoring/rules/platform-app.yaml`
- `requirements-validation.txt`
- `screenshots/README.md`
- `scripts/check-egress-policy.py`
- `scripts/database/bootstrap.sql`
- `scripts/database/local-schema.sql`
- `scripts/install-ci-tools.sh`
- `scripts/propose-gitops-promotion.sh`
- `scripts/scan-source.sh`
- `scripts/update-gitops-image.py`
- `scripts/validate-platform.sh`
- `scripts/validate-source.py`
- `security/trivy/egress-exception.yaml`
- `terraform/bootstrap/state/.terraform.lock.hcl`
- `terraform/bootstrap/state/main.tf`
- `terraform/modules/dns/main.tf`
- `terraform/modules/platform/database.tf`
- `terraform/modules/platform/main.tf`
- `terraform/modules/platform/outputs.tf`
- `terraform/modules/platform/variables.tf`
- `terraform/modules/rds/.terraform.lock.hcl`
- `terraform/modules/rds/main.tf`
- `terraform/modules/rds/outputs.tf`
- `terraform/modules/rds/tests/security.tftest.hcl`
- `terraform/modules/rds/variables.tf`
- `terraform/modules/rds/versions.tf`
- `terraform/shared/dns/.terraform.lock.hcl`
- `terraform/shared/dns/backend.tf.example`
- `terraform/shared/dns/main.tf`
- `terraform/shared/ecr/github-oidc.tf`
- `tests/test_production_contracts.py`
- `tools/ci-downloads.lock`
- `validation/README.md`
- `validation/check-compose.py`
- `validation/check-kind.py`
- `validation/compose/alertmanager.yml`
- `validation/compose/alerts.yml`
- `validation/compose/config.alloy`
- `validation/compose/dashboards.yml`
- `validation/compose/datasources.yml`
- `validation/compose/init-db.sh`
- `validation/compose/loki.yml`
- `validation/compose/nginx.conf`
- `validation/compose/prometheus.yml`
- `validation/create-env.py`
- `validation/kind/cluster.yaml`
- `validation/kind/edge.yaml`
- `validation/kind/nginx.conf`
- `validation/kind/postgres.yaml`
- `validation/kind/values.yaml`
- `validation/setup-kind.py`

### Modified or type-changed

- `.gitignore`
- `Makefile`
- `README.md`
- `app/Dockerfile`
- `app/pom.xml`
- `app/src/main/resources/application.yml`
- `app/src/test/java/com/example/platform/PlatformApplicationTests.java`
- `ci/Jenkinsfile`
- `ci/gitlab-ci.yml`
- `docker-compose.localstack.yml`
- `docs/architecture.md`
- `docs/ci-cd-flow.md`
- `docs/current-state.md`
- `docs/evidence-matrix.md`
- `docs/gitops-flow.md`
- `docs/monitoring.md`
- `docs/portfolio-case-study.md`
- `docs/portfolio-quickstart.md`
- `docs/promtail-to-alloy.md`
- `docs/runtime-validation-backlog.md`
- `docs/security.md`
- `gitops/argocd/monitoring-dev.yaml`
- `gitops/argocd/monitoring-prod.yaml`
- `gitops/argocd/monitoring-staging.yaml`
- `gitops/environments/dev/app-values.yaml`
- `gitops/environments/prod/app-values.yaml`
- `gitops/environments/staging/app-values.yaml`
- `helm/platform-app/templates/deployment.yaml`
- `helm/platform-app/templates/ingress.yaml`
- `helm/platform-app/templates/namespace.yaml`
- `helm/platform-app/values-prod.yaml`
- `helm/platform-app/values.yaml`
- `monitoring/prometheus/rules-platform-app.yaml`
- `monitoring/rbac/00-rbac-prometheus.yaml`
- `monitoring/rbac/01-network-policies.yaml`
- `monitoring/secrets/README.md`
- `terraform/envs/dev/backend.tf.example`
- `terraform/envs/dev/main.tf`
- `terraform/envs/dev/outputs.tf`
- `terraform/envs/dev/terraform.tfvars.example`
- `terraform/envs/dev/variables.tf`
- `terraform/envs/prod/backend.tf.example`
- `terraform/envs/prod/main.tf`
- `terraform/envs/prod/outputs.tf`
- `terraform/envs/prod/terraform.tfvars.example`
- `terraform/envs/prod/variables.tf`
- `terraform/envs/staging/backend.tf.example`
- `terraform/envs/staging/main.tf`
- `terraform/envs/staging/outputs.tf`
- `terraform/envs/staging/terraform.tfvars.example`
- `terraform/envs/staging/variables.tf`
- `terraform/modules/ecr/main.tf`
- `terraform/modules/eks/main.tf`
- `terraform/modules/eks/variables.tf`
- `terraform/modules/vpc/main.tf`
- `terraform/shared/ecr/backend.tf.example`
- `terraform/shared/ecr/main.tf`
