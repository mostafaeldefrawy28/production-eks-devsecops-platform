# Security architecture and threat surface

AWS execution is intentionally deferred. The [portfolio assessment](portfolio-assessment.md)
separates current-tree scanning, known historical exposure and unresolved live
cloud controls. No profile setup or cloud security validation is being attempted.

This is a portfolio foundation with explicit boundaries, not a certification or
penetration-test claim. AWS runtime controls require verification in the actual
account/cluster. Security scans report observed findings, not proof of no flaws.

| Surface/threat | Implemented mitigation | Residual work |
|---|---|---|
| Untrusted PR runs | Read-only workflow token; no AWS OIDC in validation; Sonar credentials withheld from PR analysis | Protect workflow changes, default branch, environments and runner administration |
| Credential theft in CI | GitHub OIDC short-lived AWS session; exact audience/repository/environment subjects; action commit pins and tool checksums | Verify immutable subject format and environment review/branch restrictions; legacy GitLab/Jenkins credentials remain separate |
| Bypassed/replaced artifact | Tests/Sonar/Trivy before publication; immutable ECR tags; scanned archive/checksum and same-run artifact handoff | Signing/SBOM verification/admission policy and provenance attestations are future work; malicious approved workflows remain trusted code |
| Compromised application | Non-root UID, seccomp, drop capabilities, no privilege escalation, read-only root FS, bounded resources, no mounted API token | No customer identity/tenant authorization; shared demo API token is not a SaaS IAM model |
| Lateral movement | Optional app NetworkPolicy with explicit ALB source/DB CIDRs; monitoring deny-by-default; VPC CNI enforcement enabled in addon config | Perform allow/deny probes and SG review; monitoring API HTTPS egress still needs CIDR refinement |
| Public/control-plane access | Private EKS API by default; public opt-in needs approved CIDRs; actual ACM/hostname required for ALB; public actuator denied | Validate edge rules, certificate chain, target health and private administrative access; WAF/rate limiting not configured |
| Database compromise | Private encrypted RDS, node-SG-limited 5432, forced SSL, JDBC verify-full, restricted schema owner, master secret denied to workload role | Shared node SG is coarser than per-pod SG; separate runtime/migration roles and implement tenant ownership checks before real SaaS |
| Secret leakage | Secrets Manager values initialized outside Terraform; exact-secret IRSA; ESO namespace store/SA; no default generated demo Secret | ESO-created Secrets and process env remain sensitive. Restrict readers and verify EKS at-rest protection; coordinate refresh/restart during rotation |
| Lost state/data | KMS-encrypted versioned private S3, TLS-only, lockfile, prevent_destroy; RDS backups/final snapshot/deletion protection | Cross-account/region copies and tested restoration remain required for a real recovery guarantee |
| Logs/monitoring access | Monitoring endpoints private, Grafana/receiver credentials outside Git, Loki network restricted | Legacy Loki/Promtail lifecycle debt; log/metric data may contain application information. No public unauthenticated Loki endpoint |

## Least privilege in practice

The ECR publisher can get an auth token globally (required by ECR) but upload/read
image metadata only in the one configured repository; no EKS/cluster-admin role.
The ESO IRSA subject is exactly
`system:serviceaccount:platform-ENV:platform-secrets` and can read only the
application Secret ARN. It cannot retrieve the RDS-managed master secret. KMS
rights must be extended narrowly if using a customer-managed key for that secret.

The application does not call Kubernetes and default chart RBAC is off. The
historical ConfigMap read Role remains an explicit compatibility opt-in. Its pod
service account token mount is disabled. Cloud control-plane operators, Argo and
addon controllers are separate trusted identities; do not use the ECR role for
Terraform or cluster access.

Existing Argo Applications still use the default project and automated prune;
this is a single-platform ownership model. Multi-team onboarding requires
AppProjects/resource restrictions and team RBAC. EKS creator-admin bootstrap
permissions remain a known administrative boundary to replace with explicit
access entries before shared production use.

## Dependency findings and upgrade

The actual 2026-11-02 Trivy source scan found vulnerable Jackson, embedded Tomcat,
PostgreSQL JDBC and Spring Framework transitive versions in the old Boot 3.5.16
stack. The application moved to Boot 4.0.9 (Java 17 remains supported), with modular
Flyway/web/test starters and updated auto-configuration/test packages. Endpoint,
metrics and PostgreSQL tests were rerun. No CVE was added to an ignore list to
make this upgrade pass. Check the [validation record](production-validation.md)
for the final scan result and outstanding runtime checks.

Spring's [4.0 migration guide](https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Migration-Guide)
and [framework advisory](https://spring.io/security/cve-2026-47884/) explain the
supported upgrade path and affected feature conditions. A dependency finding
alone is not proof this demo endpoint was exploitable, but updating supported
versions avoids relying on untested exclusions.

## Operational handling

Do not commit real passwords, API tokens, backend state, kubeconfig, PEM keys,
local Terraform variable files or scan outputs containing secret snippets. The
provided test credentials are disposable fixtures. Use short-lived operator
credentials, never print a JWT or Secret value during troubleshooting, and
sanitize evidence before sharing it. Review `git diff --check` and source secret
scan before publication; runtime credentials/history require separate access
review. Automatic secret rotation/reloader, network admission policy, image
signatures and multi-region recovery are future work, not implied by this source.

## Proposed network exception

The normal scanner reports three CRITICAL AWS-0104 findings and blocks
image publication/cloud release. These disclosed findings do not prevent sharing
the cleaned source as a locally validated portfolio. A **proposed exception expiring 2026-12-02** remains for comparison
only; the normal CI/source gate does not load it. There is no security-owner
approval. The HCL guard bounds ports/additional rules but does not restrict
destination identity: all traffic sharing the worker SG can reach arbitrary
IPv4 destinations on TCP/443 through NAT. AWS APIs and registries explain why
HTTPS is needed, without justifying arbitrary destinations. No CVE/secret
exception is added. The [review](architecture-decisions/008-bounded-https-egress.md)
records exact scope, intended destinations and the removal procedure. A filtered
zero is not a clean publication gate.
