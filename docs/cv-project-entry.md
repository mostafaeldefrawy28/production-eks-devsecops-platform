# CV project entry

**Production-Style AWS EKS DevSecOps Platform with GitOps & Observability**

AWS-targeted architecture; deployment intentionally pending. The bullets below
separate authored cloud controls from local execution. Choose four or five to fit
the CV rather than implying that every configured service ran on AWS.

- Designed and locally validated an EKS-targeted DevSecOps platform using
  Terraform, Kubernetes, Helm, Argo CD and GitHub Actions configuration, with
  PostgreSQL and local Prometheus/Grafana/Loki observability; AWS deployment pending.
- Authored OIDC-based AWS authentication, SonarQube/Trivy security gates and
  reviewed GitOps promotion workflows; locally verified CI boundary contracts,
  workload hardening and restricted database access. Hosted release execution
  and AWS secret integration remain unverified.
- Validated fresh Flyway schema migrations, database-outage recovery without
  application restart, local Kubernetes failure scenarios and **42 automated
  Python/Java tests** (36 Python contracts/mutations; 6 Java HTTP/integration tests).
- Remediated a CRITICAL container dependency vulnerability and verified the
  patched application image with a successful Trivy rescan without CVE ignores.
- Executed a **local** 55-second mixed-read k6 benchmark: **2,380 requests,
  43.27 req/s average, 11.74 ms aggregate p95 and zero HTTP/payload errors** under
  the documented laptop/loopback test conditions.
- Produced operational runbooks, architecture decisions, disaster-recovery
  procedures, cost analysis and failure-response documentation.

The benchmark mixed `/api/status` with authenticated work-item reads every fifth
per-VU iteration. It is not DB-only latency or production performance evidence.
The separate SIGKILL scenario recorded one request that did not return HTTP 200
before recovery; do not claim zero downtime. Cost/DR procedures are design
records, not achieved savings, restore success or RPO/RTO.

Cloud external-secret management, OIDC and GitOps controls are implemented in
source, not proven AWS runtime. Keep this distinction when shortening bullets.
See [measured results](container-validation.md) and
[technical interview explanation](portfolio-assessment.md#concise-technical-interview-explanation).

No private CV document was opened or edited in this task; this is a ready-to-use
project entry without personal/contact details.
