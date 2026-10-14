# Designing and Validating a Secure, Observable Cloud-Native Delivery Platform

## Executive Summary

This repository is a multi-environment, production-style **design and implementation** for delivering a Spring Boot service to AWS EKS. It combines Terraform, a Kubernetes Helm chart, Argo CD Applications, GitLab CI release controls, and an observability stack. The strongest demonstrated outcome is a repeatable *pre-deployment validation process*: infrastructure configuration, rendered manifests, CI gate contracts, policy paths, capacity assumptions, and Prometheus rule syntax were checked locally. It is **not** evidence that the platform was deployed to AWS or operated in production.

## Engineering Problem

Cloud-native delivery can fail at the seams between tools: valid Terraform does not prove that Pods fit on nodes, an isolated namespace can block its own metrics, and a scanner job does not prevent release unless artifact identity and job dependencies are enforced. This project explores how to make those seams visible and testable before paying for infrastructure or promoting an image.

## System Architecture

The diagram represents relationships present in source code. Dashed paths ending at AWS or a live cluster are **intended runtime paths, not deployment evidence**.

```mermaid
flowchart LR
  repo[Git repository] --> ci[GitLab CI definition]
  repo --> jenkins[Jenkinsfile - runtime unverified]
  ci --> gates[Tests, Terraform validate, Trivy, Helm, optional main SonarQube]
  gates --> release[Protected-tag release and manual approval]
  release -. image publish not tested .-> ecr[Amazon ECR target]
  release -. Draft promotion MR not tested .-> repo
  repo --> argo[Argo CD Application definitions]
  argo -. sync not tested .-> eks[AWS EKS target]
  tf[Terraform VPC, EKS, IAM, EBS CSI, shared ECR] -. apply not tested .-> eks
  tf -. apply not tested .-> ecr
  eks --> app[Spring Boot app via Helm]
  eks --> prom[Prometheus]
  eks --> am[Alertmanager]
  eks --> grafana[Grafana]
  eks --> loki[Loki]
  eks --> promtail[Promtail]
  prom -->|scrape design| app
  prom -->|alert route| am
  grafana -->|metrics queries| prom
  grafana -->|log queries| loki
  promtail -->|log push| loki
```

The local `main` branch currently has uncommitted Phase 11/12 changes. This case study describes that working tree; it does not claim the public `main` has those edits.

## Infrastructure as Code

The four Terraform roots are `terraform/envs/{dev,staging,prod}` and `terraform/shared/ecr`. Modules define VPC networking, EKS managed node groups, OIDC-backed IAM for the AWS Load Balancer Controller, and an EBS CSI add-on role. A shared ECR root is the intended owner of the image repository. A [prior local validation record](p0-static-gate-phase6.md) reports `init -backend=false -lockfile=readonly` and `validate` passing for all four roots; Phase 13 did not rerun them. The environment `removed` blocks do **not** prove a completed state migration. [State ownership must be established before any apply](ecr-state-migration-plan.md).

## Kubernetes and GitOps

The [application chart](../helm/platform-app/) defines probes, resource requests and limits, a rolling-update strategy, HPA, PDB, non-root containers, RBAC, and a ServiceMonitor. The [Argo CD Applications](../gitops/argocd/) combine chart and environment values through multi-source definitions. Source code describes reconciliation into environment namespaces; an actual Argo CD sync, ALB, DNS, TLS, and EBS volume binding have not been verified. The three monitoring Applications currently name the same in-cluster destination and monitoring namespace; whether they are intended for separate clusters must be resolved before enabling more than one. Example account IDs, hostnames, image tags, and application Secret values are not deployable credentials.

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
- The Phase 12 regression run reported 27/27 Python tests, plus NetworkPolicy and capacity validators, with exit 0. These include in-memory mutations and mocks; they are labeled as such in the [evidence matrix](evidence-matrix.md).
- A [Phase 10 report](phase10-release-readiness.md) records a prior feature-branch pipeline as 10/10; a later `main` 12/12 pipeline was **candidate-reported** in conversation. Neither is treated here as independently inspected evidence for the current uncommitted working tree or a release path.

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
