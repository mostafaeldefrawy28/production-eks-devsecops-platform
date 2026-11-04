# Designing and Validating a Secure, Observable Cloud-Native Delivery Platform

> Current portfolio scope: [locally validated platform, AWS intentionally deferred](portfolio-assessment.md).
> Historical claims and commit snapshots below retain their original dates.

> Historical baseline. The 2026-11-02 upgrade changes current application/CI/infra sources. Use [current runtime validation](container-validation.md) and [upgrade report](production-upgrade-report.md) for new claims; evidence below retains its original scope.

## Executive Summary

**Role:** Platform / DevSecOps engineering case study. **Problem:** catch failures at the boundaries between infrastructure, delivery and observability before a release. **Stack:** Terraform, AWS EKS *target*, Kubernetes, Helm, Argo CD, GitLab CI, Prometheus, Grafana and Loki.

**Verified or recorded checks:** four Terraform roots passed local `init`/`validate` in the [Phase 6 record](p0-static-gate-phase6.md); Phase 14 reran 27/27 Python tests locally; Phase 12 ran real strict `promtool` lint for 32 custom rules, while 227 rendered vendor rules per environment passed syntax only with a [documented lint exception](evidence-matrix.md). GitLab's public API shows [12 successful validation jobs on `1f089a4`](https://gitlab.com/defo14/production-eks-devsecops-platform/-/pipelines/2947334170); that is **not** a pipeline for the newer local `b5e878d` commit.

**Boundary:** this is a production-style design with local static evidence, not an AWS deployment or a production-operations case study. Published `main` currently points to `1f089a4`; local `main` and the pushed `phase13/observability-portfolio` branch point to `b5e878d`. These documentation revisions are not yet published.

### Why this matters to a small engineering team

The repeatable checks make integration assumptions reviewable before an expensive or risky release: manifests are rendered, capacity and NetworkPolicy paths are modeled, CI bypass cases are tested, and rule syntax is checked by the real tool. This is a risk-reduction method, **not** measured savings in cost, delivery time or uptime.

## Engineering Problem

Cloud-native delivery can fail at the seams between tools: valid Terraform does not prove that Pods fit on nodes, an isolated namespace can block its own metrics, and a scanner job does not prevent release unless artifact identity and job dependencies are enforced. This project explores how to make those seams visible and testable before paying for infrastructure or promoting an image.

## System Architecture

The left side shows source/configuration and recorded validation. **Every dashed edge and every node in the target-runtime group is an unobserved design path, not deployment evidence.** The release path is separate from ordinary validation and requires a protected tag plus manual approval.

```mermaid
flowchart LR
  subgraph source[Repository and validation definitions]
    repo[Git source] --> tf[Terraform modules and four roots]
    repo --> chart[Helm and monitoring manifests]
    repo --> argo[Argo CD Application manifests]
    repo --> ci[GitLab CI YAML]
    ci --> checks[Normal branch, MR and main validation]
    ci --> release[Protected-tag release jobs plus manual approval]
  end
  subgraph target[Target runtime - not verified]
    eks[AWS EKS]
    ecr[Amazon ECR]
    app[Spring Boot Pods]
    prom[Prometheus and Alertmanager]
    grafana[Grafana]
    loki[Loki and Promtail]
  end
  tf -. planned apply .-> eks
  tf -. planned apply .-> ecr
  chart -. planned install .-> eks
  argo -. planned sync .-> eks
  release -. untested image publication .-> ecr
  release -. untested Draft promotion MR .-> repo
  eks -. planned workloads .-> app
  eks -. planned workloads .-> prom
  eks -. planned workloads .-> grafana
  eks -. planned workloads .-> loki
  prom -. planned scrape .-> app
  grafana -. planned queries .-> prom
  grafana -. planned queries .-> loki
  app -. planned log shipping .-> loki
```

The monitoring Application manifests for dev, staging and prod currently point to **the same in-cluster server and `monitoring` namespace**, with identical `kube-prometheus-stack` and `loki-stack` release names. The diagram does not imply three isolated clusters or three safe simultaneous syncs.

## Infrastructure as Code

The four Terraform roots are `terraform/envs/{dev,staging,prod}` and `terraform/shared/ecr`. Modules define VPC networking, EKS managed node groups, OIDC-backed IAM for the AWS Load Balancer Controller, and an EBS CSI add-on role. A shared ECR root is the intended owner of the image repository. A [prior local validation record](p0-static-gate-phase6.md) reports `init -backend=false -lockfile=readonly` and `validate` passing for all four roots; Phase 13 did not rerun them. The environment `removed` blocks do **not** prove a completed state migration. [State ownership must be established before any apply](ecr-state-migration-plan.md).

## Kubernetes and GitOps

The [application chart](../helm/platform-app/) defines probes, resource requests and limits, a rolling-update strategy, HPA, PDB, non-root containers, RBAC, and a ServiceMonitor. The [Argo CD Applications](../gitops/argocd/) combine chart and environment values through multi-source definitions. Source code describes intended reconciliation; an actual Argo CD sync, ALB, DNS, TLS, and EBS volume binding have not been verified. **Deployment blocker:** the three monitoring Applications target the same in-cluster destination and `monitoring` namespace, and use the same Helm release names. Before enabling them together, choose either environment-specific destination clusters or separate namespaces/release names after reviewing cluster-scoped chart resources and shared monitoring dependencies. Neither option has been implemented or tested. Example account IDs, hostnames, image tags, and application Secret values are not deployable credentials.

## Secure CI/CD

[GitLab CI](../ci/gitlab-ci.yml) runs validation separately from release. Normal branch, Merge Request, and `main` validation rules do not select image publication. The release path is limited in YAML to a protected `release-v*` tag, requires a SonarQube Quality Gate, scans the saved image archive before a blocking manual ECR push, verifies its checksum again at push, and makes GitOps promotion depend on successful publication. Promotion proposes a Draft Merge Request rather than pushing protected `main` directly. [Local contract tests](../tests/test_ci_gates.py) exercise negative cases with mocks and stubs; they are **not** proof of GitLab Runner, ECR, or GitOps release runtime. The [Jenkinsfile](../ci/Jenkinsfile) includes `waitForQualityGate abortPipeline: true`, but no current Jenkins server run is evidenced.

## Observability and Reliability

The pinned kube-prometheus-stack chart supplies Prometheus, Alertmanager, and Grafana; the pinned Loki stack supplies Loki and Promtail. Application metrics are exposed through Actuator/Micrometer. Phase 11 corrected Promtail's Loki Service URL, replaced an ineffective Promtail ServiceMonitor with a targeted PodMonitor, removed duplicate or non-matching monitors, and changed an Alertmanager health rule to compare ready replicas with desired replicas. The [NetworkPolicy model](p0-network-policy-model.md) checks intended allow/deny paths, and the [capacity model](p0-capacity-model.md) budgets rendered requests with a 20% raw-capacity reserve. Neither model proves packet delivery, node scheduling, or failure recovery. Grafana and Loki are single-replica designs; Prometheus/Alertmanager replica counts alone do not make the whole stack highly available.

## Engineering Challenges and Resolutions

| Challenge observed in source or render | Resolution or present decision | What remains unproved |
| --- | --- | --- |
| A monitoring quota check missed node-level scheduling pressure | Rendered request accounting and explicit environment capacity profiles | Actual Node Allocatable, topology and node-loss behavior |
| Isolated monitoring workloads needed both egress and ingress paths | Workload-specific policies and static positive/negative connection tests | EKS VPC CNI behavior, including `hostNetwork` paths |
| Promtail pointed to `loki`, while the chart rendered `loki-stack` | Client URL corrected; targeted Promtail PodMonitor added | Logs arriving in Loki and appearing in Grafana |
| Alertmanager alert assumed three members in every environment | Compare ready StatefulSet replicas with desired replicas | Alert evaluation and notification delivery |
| A production Ingress values block produced no Ingress | Removed the misleading block; external access requires a real design | Authorized hostname, TLS, controller and access policy |
| Missing `promtool` previously gave a misleading success | Rule extraction now fails closed; actual v2.48.0 syntax checks were run | Rule evaluation against live series |

## Testing and Validation

- A [prior P0 record](p0-static-gate-phase6.md) reports Terraform `init`/`validate` success for all four roots without a backend or AWS access. This is a recorded local static result, not an AWS plan.
- Phase 11 locally ran Helm lint/template for both monitoring charts across dev, staging and prod, 25 Python tests, NetworkPolicy and capacity validators, YAML parsing, and Kustomize. All returned exit 0 in that run.
- Phase 12 used the official Prometheus **v2.48.0** `promtool` after SHA-256 verification: 24 application rules and 8 observability rules passed strict lint; each environment's rendered vendor chart passed syntax with 227 rules. Strict vendor duplicate-rule lint returned exit 3 for `code_verb:apiserver_request_total:increase1h`, whose four source expressions select different HTTP code ranges. Their outputs *appear* disjoint from the render, but this is not runtime proof. Syntax-only `--lint=none` was an explicit vendor exception. Invalid PromQL returned exit 1; missing `promtool` returned exit 2.
- Phase 14 reran the 27/27 Python tests, NetworkPolicy and capacity validators, application Helm lint/template for dev, Terraform formatting check, and `git diff --check`; each returned exit 0. The Python suite includes in-memory mutations and mocks, labeled as such in the [evidence matrix](evidence-matrix.md). This rerun did **not** include real `promtool` or all monitoring chart renders.
- GitLab's public pipeline/job metadata independently shows [10/10 successful jobs on feature commit `d1f6d27`](https://gitlab.com/defo14/production-eks-devsecops-platform/-/pipelines/2947211080) and [12/12 on `main` commit `1f089a4`](https://gitlab.com/defo14/production-eks-devsecops-platform/-/pipelines/2947334170). Job logs were not inspected. The public API returned no pipeline for `b5e878d` at review time. Neither historical pipeline proves a protected-tag release or the unpublished documentation edits.

The [safe local verification guide](portfolio-quickstart.md) lists available commands and prerequisites; it does not require AWS credentials or deployment.

An older [baseline report](baseline-validation.md) called PrometheusRule syntax a pass while also saying `promtool` was unavailable. The Phase 12 tool execution above, not that baseline label, is the syntax evidence.

## Security and Operational Limitations

An old Grafana administrator password remains in public Git history; whether it was used is unresolved. Treat it as exposed, verify usage and rotate/invalidate it where applicable before actively sharing the repository. Current files use an existing Kubernetes Secret reference, not a committed password manifest. GitLab's `Pipelines must succeed`, protected-tag permissions, runner/variable restrictions, and actual release behavior require UI or runtime confirmation. SonarQube and Jenkins runtime, AWS EKS, ECR state ownership, EBS PVCs, alert notifications, Loki retention, and ingress remain unverified. Loki's configured `retention_period` is **not** proof of deletion, and the pinned Loki stack chart is deprecated. The [runtime backlog](runtime-validation-backlog.md) separates publication blockers from optional production validation.

## Key Engineering Lessons

Configuration presence is not operational evidence. Test rendered artifacts rather than only source values; make negative tests demonstrate that gates fail; preserve the identity of the image between scan and publication; and name assumptions that only a real cluster, CI server, or cloud account can verify. A candid scope boundary is more useful to reviewers than a production-readiness claim unsupported by runtime data.

## Portfolio Summary (115 words)

Designed a multi-environment DevSecOps platform for a Spring Boot service using Terraform, Kubernetes, Helm, Argo CD, and GitLab CI. The repository models AWS EKS networking, managed nodes, IAM integration, EBS storage, and shared ECR ownership, while release configuration separates validation from protected, manually approved image publication. I focused on the seams between components: verifying rendered monitoring resources, testing NetworkPolicy paths, checking capacity against resource requests, and making Prometheus rule validation fail closed. Local static tests and real Prometheus syntax checks provide reproducible evidence; CI release, SonarQube, Jenkins, and AWS runtime behavior remain open validation items. The project demonstrates engineering judgment through explicit trade-offs, negative tests, and documented limitations rather than claiming an unverified production deployment.

## Evidence-Based CV Bullets

- Designed Terraform roots for dev, staging, prod, and shared ECR ownership; documented local backend-free validation for all four while keeping AWS deployment and state migration explicitly unverified.
- Hardened GitLab CI release configuration with protected-tag selection, mandatory scan gates, checksum-verified image transfer, manual ECR publication, and Draft-MR GitOps promotion; exercised failure paths with local contract tests, not a production release.
- Corrected monitoring discovery and replica-aware alerting rules; validated 32 custom Prometheus rules with real `promtool` and rendered vendor rule syntax across three environments, documenting the vendor lint exception and pending runtime checks.
