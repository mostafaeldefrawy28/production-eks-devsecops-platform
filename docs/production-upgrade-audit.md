# Production upgrade audit and implementation plan

Audit date: 2026-11-02. Scope: tracked platform sources, CI definitions, application,
Terraform roots/modules, Helm/GitOps, monitoring, scripts/tests, and the separate
on-prem track. Generated `.terraform`, `target`, `rendered`, VM artifacts and the
personal career workspace are not platform source and are not migration targets.
The working tree was clean before work began. No cloud deployment is authorized
by this implementation exercise; changes remain local for review.

## Original architecture

Spring Boot 3.5/Java 17 stateless demo → non-root Docker image → shared ECR.
GitLab protected-tag release builds an image archive, scans it, checks its hash,
publishes after approval, and proposes a Draft GitOps MR. Jenkins is an alternate
pipeline. Argo CD uses multi-source Applications for Helm values and monitoring.
Three Terraform roots create VPC/EKS/ALB IRSA/EBS CSI; ECR already has its own state
and explicit migration guards. Prometheus, Grafana, Alertmanager, Loki/Promtail,
RBAC, HPA, PDB and monitoring NetworkPolicies exist. LocalStack/registry and an
independent Vagrant/Ansible HA lab must be preserved.

## Preserve

- Shared ECR state ownership and migration guard; do not recreate a repository.
- GitLab scan-before-publish, checksum, approval and Draft MR contracts.
- Application homepage/status/actuator API and container hardening.
- Environment capacity profiles, monitoring policy tests and dashboard provisioning.
- Existing on-prem work, screenshots and evidence limitations.

## Findings

| Finding | Impact | Action |
|---|---|---|
| No GitHub Actions path | Target platform workflow absent | Add read-only PR CI and protected, manual OIDC release |
| Identical Terraform root stacks | Changes drift across environments | Shared platform module; explicit moved blocks preserve addresses |
| EKS public endpoint lacks CIDR input | API defaults to world reachable | Private endpoint plus explicit public CIDR guard |
| RDS/real persistence absent | Demo cannot exercise DB recovery | Optional PostgreSQL profile, Flyway, RDS and ESO wiring |
| Demo secret is unused by Java | Placeholder looks like a working integration | Disable by default; wire only when explicitly enabled |
| Fake ACM/domain in default ingress | Default deployment cannot serve TLS | Disable ingress until real inputs supplied; validate ALB inputs |
| HTTP bucket metrics not enabled | p95 query has no source histogram | Enable Micrometer histogram and test the exported series |
| App alert rules not an Argo source | Alerts may never be installed | Dedicated rule directory/source |
| OOM reason is a gauge used with increase | Misses real OOM events | Correlate restart counter with termination reason |
| App namespaces have no traffic isolation | Monitoring policy alone is insufficient | Opt-in workload policy with explicit ALB/database CIDRs |
| Legacy Promtail/Loki charts | Lifecycle/compatibility debt | Preserve legacy path, add opt-in Alloy collector and migration steps |
| Missing load/DR/cost/runbooks/ADRs | Operational claims lack repeatable procedures | Add measured load script and operational documentation |
| Jenkins default promotion pushes directly | Can bypass reviewed GitOps flow | Default promotion off; use a review branch and credential helper |

## Concise sequence

1. Record baseline and this audit before implementation.
2. Add optional database-backed API without changing the default stateless mode.
3. Consolidate Terraform with migration addresses; add opt-in RDS, exact-secret IRSA,
   OIDC release role, DNS/ACM, and protected remote-state bootstrap.
4. Wire Helm/ESO/ALB/NetworkPolicy and reviewed GitOps promotion coherently.
5. Add GitHub CI, real negative contract tests, metrics/logging and k6.
6. Document architecture, deployment, incidents, recovery, cost and decisions.
7. Run available checks; record actual results and unavailable runtime checks.

## Baseline execution

Python suite: 27 tests, one failure because the Helm repository index cache was
absent; capacity mutation test requires the pinned upstream monitoring charts.
Terraform 1.15.3, Helm 3.16.2, kubectl, Java 21 and Python available. Maven,
promtool, actionlint, Trivy, k6 and a working Docker daemon were initially absent.
Docker Desktop integration reports unavailable in this WSL distro. These are
environment facts, not application failures. Final results are recorded separately
in [validation](production-validation.md).
