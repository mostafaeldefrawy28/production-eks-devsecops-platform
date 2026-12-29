# Production EKS DevSecOps Platform with GitOps and Observability

[![CI](https://github.com/mostafaeldefrawy28/production-eks-devsecops-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/mostafaeldefrawy28/production-eks-devsecops-platform/actions/workflows/ci.yml)

This project models a Spring Boot service on AWS EKS with Terraform, Helm, Argo CD and Prometheus, Grafana and Loki. **The evidence covers local checks and GitHub Actions validation. AWS deployment, protected releases and live observability remain unverified.**

GitHub is the source of truth. Argo CD reads the chart and environment values from GitHub `main`. The [GitLab mirror](https://gitlab.com/defo14/production-eks-devsecops-platform) carries the separate release definitions. The [archive/gitlab-history](https://github.com/mostafaeldefrawy28/production-eks-devsecops-platform/tree/archive/gitlab-history) branch preserves the earlier GitLab history.

## Contents

- [Portfolio evidence](#portfolio-evidence)
- [Architecture](#architecture)
- [Tools and integrations](#tools-and-integrations)
- [Platform status](#platform-status)
- [Repository structure](#repository-structure)
- [Quick start](#quick-start)
- [Local application run](#local-application-run)
- [LocalStack image pipeline test](#localstack-image-pipeline-test)
- [Terraform and EKS](#terraform-and-eks)
- [CI/CD](#cicd)
- [GitOps with Argo CD](#gitops-with-argo-cd)
- [Helm deployment](#helm-deployment)
- [Monitoring and logging](#monitoring-and-logging)
- [Security and DevSecOps](#security-and-devsecops)
- [Design decisions & trade-offs](#design-decisions--trade-offs)
- [What I would do next](#what-i-would-do-next)
- [Validation commands](#validation-commands)
- [Troubleshooting](#troubleshooting)
- [Cleanup](#cleanup)
- [Screenshots](#screenshots)
- [CV bullets](#cv-bullets)

## Portfolio Evidence

Start with the [case study](docs/portfolio-case-study.md), [claim-to-evidence matrix](docs/evidence-matrix.md), [safe local checks](docs/portfolio-quickstart.md), and [runtime/publication backlog](docs/runtime-validation-backlog.md). They distinguish source code, real static tests, mock-based CI tests, historical pipeline results, and unverified runtime behavior. Do not use a green validation pipeline as evidence of AWS deployment or ECR/GitOps release.

## Architecture

The diagram shows source-defined validation and the intended, runtime-unverified release and deployment paths.

```mermaid
flowchart TD
    Git[Git repository] --> Validate[Branch / MR / main validation]
    Git --> Tag[Protected release-vX.Y.Z tag]
    subgraph Release["Source-defined protected release controls"]
      Tag --> Gates[Mandatory validation and SonarQube gate]
      Gates --> Build[Build and Trivy image scan]
      Build --> Approval[Manual publication approval]
      Approval --> ECR[Amazon ECR]
      ECR --> Proposal[Manual Draft GitOps MR]
      Proposal --> Review[Reviewed values change]
    end
    subgraph Runtime["Intended AWS runtime — unverified"]
      TF[Terraform environment roots] -.-> EKS[AWS EKS]
      Argo[Argo CD] -.-> EKS
      EKS -.-> Obs[Prometheus / Grafana / Loki / Alertmanager]
    end
    Review -.-> Argo
    ECR -.-> EKS
```

GitHub Actions validates pull requests and pushes to `main`. The protected-tag path in the diagram belongs to the GitLab mirror. Its manual GitOps job proposes a draft merge request on GitLab. Argo CD reads GitHub, so a promotion must reach GitHub `main` before it can affect that source. Automatic synchronization between the two hosts remains unverified.

See the [case-study architecture](docs/portfolio-case-study.md#system-architecture), [component and AWS details](docs/architecture.md), and the [CI/CD flow](docs/ci-cd-flow.md).

## Tools and integrations

AWS EKS, Amazon ECR, Terraform, IAM/OIDC, Docker, Spring Boot, Maven, GitHub Actions, GitLab CI, Jenkins, SonarQube, Trivy, Checkov, Helm, Kubernetes, Argo CD, Prometheus, Grafana, Alertmanager, Loki, Promtail, ServiceMonitor, PrometheusRule, HPA, PDB, RBAC, ConfigMaps, Secrets, and Ingress TLS placeholders.

## Platform Status

This repository contains source for an intended managed AWS EKS platform, not evidence of a deployed cluster. Its historical baseline, AWS-dependent areas, and known placeholders are documented in [docs/current-state.md](docs/current-state.md), with older results in [docs/baseline-validation.md](docs/baseline-validation.md).

The [GitHub Actions run for `184003b`](https://github.com/mostafaeldefrawy28/production-eks-devsecops-platform/actions/runs/52229691371) passed all four validation jobs on `main`. The [local validation transcript](docs/evidence/gitops-validation.txt) records the checks on this change, including deliberate failures in an isolated copy.

The second platform track is a self-managed [on-prem HA Kubernetes lab](onprem/README.md). It is being added incrementally without replacing the EKS path. New on-prem logging will use Grafana Alloy; the existing EKS Promtail path remains supported during the documented [Promtail-to-Alloy migration](docs/promtail-to-alloy.md).

## Repository Structure

| Path | Purpose |
| --- | --- |
| [`app/`](app/) | Spring Boot application, tests and Dockerfile |
| [`terraform/`](terraform/) | AWS modules, environment roots and shared ECR root |
| [`helm/platform-app/`](helm/platform-app/) | Kubernetes packaging and production controls |
| [`gitops/`](gitops/) | Argo CD application manifests and per-environment Helm values |
| [`monitoring/`](monitoring/) | Prometheus, Grafana, Alertmanager, Loki and Promtail configuration |
| [`ci/`](ci/) | GitLab and Jenkins pipeline definitions |
| [`.github/workflows/ci.yml`](.github/workflows/ci.yml) | GitHub validation workflow |
| [`security/`](security/) | Trivy, Checkov and SonarQube configuration |
| [`scripts/`](scripts/) and [`Makefile`](Makefile) | Local validation and operational commands |
| [`onprem/`](onprem/) | Separate on-prem HA Kubernetes lab |
| [`docs/`](docs/) | Architecture, runbooks, evidence and release-readiness documentation |

See the detailed [repository tree](docs/deployment-runbook.md#repository-structure).

## Quick Start

Run a full local application smoke test:

```bash
make docker-web APP_PORT=18080
```

Open:

```text
http://127.0.0.1:18080
```

Stop the container when finished:

```bash
make docker-stop APP_PORT=18080
```

Run the AWS-free image pipeline smoke test:

```bash
make localstack-ecr-smoke
```

Run portable validation:

```bash
./scripts/validate.sh
```

## Local Application Run

The Spring Boot demo application exposes a browser homepage, an API status endpoint, and actuator health endpoints.

```bash
make docker-run APP_PORT=18080
make docker-smoke APP_PORT=18080
```

Expected smoke endpoints:

```text
http://127.0.0.1:18080/
http://127.0.0.1:18080/api/status
http://127.0.0.1:18080/actuator/health/readiness
http://127.0.0.1:18080/actuator/health/liveness
```

Do not run `make docker-stop` before opening the browser. A foreground `docker run` keeps the terminal attached to logs, so the Makefile uses detached containers for local testing.

## LocalStack Image Pipeline Test

Exercise the local image build/push/pull flow without AWS credentials:

```bash
make localstack-ecr-smoke
make localstack-down
```

The test uses LocalStack and an internal Docker registry. The optional API mode requires a LocalStack token with ECR support. GitLab also defines a manual AWS-free `localstack-image-pipeline` job.

See the [LocalStack runbook](docs/deployment-runbook.md#localstack-image-pipeline-test) for endpoints, API-mode setup and cleanup. This local flow does not verify the GitLab image scan or AWS ECR publication jobs.

## Terraform and EKS

Terraform defines a VPC and subnets, managed EKS node groups, ECR, IAM/OIDC and remote-state examples for `dev`, `staging` and `prod`. The shared ECR root has its own configuration and lockfile.

The committed provider lockfiles cover all four roots. Validate with the same backend-free command sequence as CI:

```bash
terraform fmt -recursive -check terraform
for tf_root in terraform/envs/dev terraform/envs/staging terraform/envs/prod terraform/shared/ecr; do
  terraform -chdir="$tf_root" init -backend=false -input=false -lockfile=readonly
  terraform -chdir="$tf_root" validate
done
```

Real plans and applies require AWS access and intentional cost review. See the [Terraform and EKS runbook](docs/deployment-runbook.md#terraform-and-eks) for environment preparation and deployment commands, and the [shared ECR state migration plan](docs/ecr-state-migration-plan.md).

## CI/CD

| Path | Scope |
| --- | --- |
| [GitHub Actions](.github/workflows/ci.yml) | Maven Checkstyle/tests, four Terraform roots, Helm, Prometheus/observability and Trivy FS validation |
| [GitLab mirror pipeline](ci/gitlab-ci.yml) | Validation, protected-tag ECR release and draft GitOps promotion definitions, optional LocalStack validation |
| [Jenkins](ci/Jenkinsfile) | Separate, runtime-unverified pipeline |

On the mirror, a protected `release-vX.Y.Z` tag requires a passing SonarQube Quality Gate, an image scan and manual approval for ECR publication and the draft GitOps merge request. Without SonarQube configuration, ordinary mirror validation reports `not configured`.

See the [delivery runbook](docs/delivery-runbook.md#cicd) for job details, variables, Jenkins tools and credentials, and the [release readiness guide](docs/phase10-release-readiness.md) for remaining runtime checks.

## GitOps with Argo CD

The [Argo CD applications](gitops/argocd/) use the GitHub repository and `main` for both the Helm chart and the [environment values](gitops/environments/). The [example environment](.env.example) and [OCI source label](app/Dockerfile) identify the same project. The local override uses `platform-app:local` with one replica and disables ingress and autoscaling.

**Image references.** The [GitHub workflow](.github/workflows/ci.yml) only validates. It defines no GHCR image or tags. The [mirror release jobs](ci/gitlab-ci.yml) use ECR with the repository `platform-app` and default region `us-east-1`. They derive the tag from the target environment, pipeline ID and short commit SHA.

```text
${AWS_ACCOUNT_ID}.dkr.ecr.${AWS_REGION}.amazonaws.com/${ECR_REPOSITORY}:${TARGET_ENV}-${CI_PIPELINE_IID}-${CI_COMMIT_SHORT_SHA}
```

The example account `123456789012` and the `dev-bootstrap`, `staging-bootstrap` and `prod-bootstrap` tags are placeholders. The repository has no verified published image for those environments. The release job checks the published URI before proposing a change to the selected values file. The chart's `dev-placeholder` and environment-specific `*-latest` examples also need a real image reference before deployment.

The example DNS names, API URLs, ACM certificate ARN, TLS Secret names and demo secret require environment-specific configuration. The [security notes](docs/security.md) describe the required replacements.

See the [Argo CD runbook](docs/deployment-runbook.md#gitops-with-argo-cd) for installation, public/private repository configuration, optional monitoring Applications and the Minikube override. See the [GitOps flow](docs/gitops-flow.md) for the intended reconciliation and rollback model.

## Helm Deployment

Validate the dev chart without a cluster:

```bash
helm lint helm/platform-app -f gitops/environments/dev/app-values.yaml
helm template platform-app-dev helm/platform-app \
  -f gitops/environments/dev/app-values.yaml \
  --namespace platform-dev
```

Production-style chart controls include health probes, namespaces, resource limits, HPA, PDB, scoped RBAC, config and secret templates, TLS/ACM placeholders, rolling updates, non-root security contexts and ServiceMonitors.

See the [Helm deployment runbook](docs/deployment-runbook.md#helm-deployment) for Minikube image loading, install overrides and local port-forwarding, and the [full chart controls](docs/deployment-runbook.md#kubernetes-production-controls).

## Monitoring and Logging

The stack uses kube-prometheus-stack and optional Loki/Promtail. Configuration includes namespace and RBAC hardening, quotas, NetworkPolicies, alert rules, retention, dashboard provisioning and monitoring of the observability components themselves.

Use the [monitoring runbook](docs/monitoring-runbook.md) for prerequisites, installation on Minikube or EKS, storage and cost considerations, dashboard access, alert rules, ServiceMonitors and runtime success criteria.

- [Grafana credential procedure](monitoring/secrets/README.md)
- [Grafana dashboard provisioning and rollback](monitoring/grafana/README.md)
- [Promtail-to-Alloy migration](docs/promtail-to-alloy.md)

## Security and DevSecOps

The platform defines Trivy filesystem and image scanning, optional Checkov IaC scans, SonarQube Quality Gate, immutable image tags, scoped IAM/RBAC and runtime-only secret handling. Production credentials, TLS certificates and account-specific backend settings must be provisioned separately; see the [security notes](docs/security.md), including the historical Grafana credential finding.

The [security and promotion runbook](docs/delivery-runbook.md#security-and-devsecops) contains scan commands, secret management options, immutable-tag examples and the environment promotion model. The mirror defines manual publication of the scanned artifact and a separate draft promotion request.

## Design decisions & trade-offs

- Separate Terraform roots for dev, staging, production and shared ECR isolate state and environment changes. The benefit is smaller review and failure boundaries, while shared module updates still require validation across every root.
- Managed EKS and Helm provide a common Kubernetes deployment model with probes, HPA, PDB and scoped RBAC. The trade-off is AWS control-plane and worker cost plus the operational work of configuring networking, IAM and ingress.
- Argo CD reads reviewed environment-specific values and the release pipeline proposes a Draft merge request for promotion. This leaves an auditable approval point, at the cost of extra coordination during releases and rollback.
- Protected-tag releases require quality and security gates plus manual publication. This reduces the chance of publishing an unreviewed image but depends on configured GitLab runners, registry credentials and SonarQube availability.
- Prometheus, Grafana and optional Loki/Promtail provide a consistent observability design across environments. Retention, storage, access control and alert tuning add operational overhead, and runtime behavior still needs testing.

## What I would do next

- Validate an authorized EKS environment including IAM, network policies, ingress and workload health, then record the teardown and actual costs.
- Exercise the protected-tag release and GitOps promotion/rollback against a real runner and document each gate.
- Run alert firing, dashboard and log-ingestion checks and complete the documented Alloy migration.

## Validation Commands

Run all portable checks:

```bash
./scripts/validate-phase0.sh
./scripts/validate.sh
```

Run key checks individually:

```bash
terraform fmt -recursive -check terraform
terraform -chdir=terraform/envs/dev init -backend=false -input=false -lockfile=readonly
terraform -chdir=terraform/envs/dev validate

helm lint helm/platform-app -f gitops/environments/dev/app-values.yaml
helm template platform-app-dev helm/platform-app \
  -f gitops/environments/dev/app-values.yaml \
  --namespace platform-dev

./scripts/check-prometheus-rules.py \
  monitoring/prometheus/rules-platform-app.yaml \
  monitoring/observability/01-observability-stack-monitoring.yaml

trivy fs --config security/trivy/trivy.yaml .
```

`kubectl --dry-run=client` may still perform API discovery with recent kubectl versions, so run Kubernetes dry-runs only when your kubeconfig points to a reachable cluster.

## Troubleshooting

See the [troubleshooting guide](docs/deployment-runbook.md#troubleshooting) for GitLab Python/YAML and AWS CLI errors, Argo CD repository access, stale Kubernetes contexts, interrupted Helm installs, Prometheus scraping, Promtail logs, alert rules and operational commands.

## Cleanup

Stop only the local application and LocalStack resources when your smoke tests finish:

```bash
make docker-stop APP_PORT=18080
make localstack-down
```

For intentional AWS teardown, see the [cleanup runbook](docs/deployment-runbook.md#cleanup). Review ownership, costs and remaining cloud resources before destroying anything.

## Screenshots

- [Rendered architecture diagram (PNG)](docs/screenshots/architecture.png) — exported from the source-defined diagram above. The release control path and intended AWS runtime are labeled explicitly.
- [December 23, 2026 local static validation output](docs/evidence/round7-static-validation.txt) — Terraform formatting, three Helm environment lint/render checks, 27 Python tests and syntax checks for 32 Prometheus rules. The [GitHub main run on 16992c9](https://github.com/mostafaeldefrawy28/production-eks-devsecops-platform/actions/runs/51237026341) completed successfully.

The diagram describes the design. The command output records the local checks. AWS console, EKS workloads, GitOps reconciliation, dashboards from a deployed EKS environment and protected-tag release screenshots remain in the [runtime evidence backlog](docs/runtime-validation-backlog.md). See the [screenshot checklist](docs/deployment-runbook.md#screenshots).

## CV Bullets

Use the three [evidence-based CV bullets](docs/portfolio-case-study.md#evidence-based-cv-bullets), not a claim of deployed AWS EKS or a completed release. They distinguish locally validated Terraform, tested CI gate definitions, and Prometheus rule syntax from unverified AWS, Jenkins, SonarQube and GitOps runtime.
