# Production EKS DevSecOps Platform with GitOps and Observability

[![CI](https://github.com/mostafaeldefrawy28/production-eks-devsecops-platform/actions/workflows/ci.yml/badge.svg)](https://github.com/mostafaeldefrawy28/production-eks-devsecops-platform/actions/workflows/ci.yml)

Production-style DevSecOps portfolio project with Terraform, a Spring Boot application, GitLab CI release definitions, a GitHub Actions validation workflow, GitOps manifests, and Prometheus/Grafana/Loki configuration. **AWS EKS deployment, protected-tag release, and end-to-end observability runtime have not been verified.**

This project consolidates the strongest patterns from the original DevOps project ideas into one standalone, recruiter-friendly, engineer-runnable platform. It is intentionally structured as an end-to-end platform rather than separate tutorials.

## Contents

- [Architecture](#architecture)
- [Portfolio Evidence](#portfolio-evidence)
- [Tools Used](#tools-used)
- [Platform Status](#platform-status)
- [Repository Structure](#repository-structure)
- [Quick Start](#quick-start)
- [Local Application Run](#local-application-run)
- [LocalStack Image Pipeline Test](#localstack-image-pipeline-test)
- [Terraform and EKS](#terraform-and-eks)
- [CI/CD](#cicd)
- [GitOps with Argo CD](#gitops-with-argo-cd)
- [Helm Deployment](#helm-deployment)
- [Monitoring and Logging](#monitoring-and-logging)
- [Security and DevSecOps](#security-and-devsecops)
- [Validation Commands](#validation-commands)
- [Troubleshooting](#troubleshooting)
- [Cleanup](#cleanup)
- [CV Bullets](#cv-bullets)

## Portfolio Evidence

Start with the [case study](docs/portfolio-case-study.md), [claim-to-evidence matrix](docs/evidence-matrix.md), [safe local checks](docs/portfolio-quickstart.md), and [runtime/publication backlog](docs/runtime-validation-backlog.md). They distinguish source code, real static tests, mock-based CI tests, historical pipeline results, and unverified runtime behavior. Do not use a green validation pipeline as evidence of AWS deployment or ECR/GitOps release.

## Architecture

The [case-study diagram](docs/portfolio-case-study.md#system-architecture) separates source configuration from unverified runtime paths. In the current GitLab YAML, normal branch/MR/`main` validation does not publish images. A protected-tag release requires successful gates and manual approval; the GitOps job proposes a Draft MR rather than directly updating protected `main`.

The intended release principle is scan before publication, then propose reviewed GitOps value changes. Argo CD reconciliation and the protected release path still need runtime validation; ordinary validation pipelines do not push images or deploy workloads.

## Tools Used

AWS EKS, Amazon ECR, Terraform, IAM/OIDC, Docker, Spring Boot, Maven, Jenkins, GitLab CI, SonarQube, Trivy, Checkov, Helm, Kubernetes, Argo CD, Prometheus, Grafana, Alertmanager, Loki, Promtail, ServiceMonitor, PrometheusRule, HPA, PDB, RBAC, ConfigMaps, Secrets, and Ingress TLS placeholders.

## Platform Status

This repository contains source for an intended managed AWS EKS platform, not evidence of a deployed cluster. Its historical baseline, AWS-dependent areas, and known placeholders are documented in [docs/current-state.md](docs/current-state.md), with older results in [docs/baseline-validation.md](docs/baseline-validation.md).

GitLab `main` validation reports SonarQube availability explicitly. When `SONAR_HOST_URL` or `SONAR_TOKEN` is configured, the mandatory Quality Gate runs and fails if the configuration is incomplete or the gate fails. With neither variable set, the pipeline reports **SonarQube not configured**; it does not claim a SonarQube pass. Protected-tag releases always require a successful SonarQube Quality Gate. GitLab release runtime and AWS EKS runtime remain unverified; see [Phase 10 release readiness](docs/phase10-release-readiness.md).

The second platform track is a self-managed [on-prem HA Kubernetes lab](onprem/README.md). It is being added incrementally without replacing the EKS path. New on-prem logging will use Grafana Alloy; the existing EKS Promtail path remains supported during the documented [Promtail-to-Alloy migration](docs/promtail-to-alloy.md).

## Repository Structure

```text
production-eks-devsecops-platform/
  README.md
  Makefile
  .env.example
  docker-compose.localstack.yml
  docs/
    architecture.md
    ci-cd-flow.md
    gitops-flow.md
    monitoring.md
    security.md
  app/
    Dockerfile
    pom.xml
    src/
  ci/
    Jenkinsfile
    gitlab-ci.yml
  terraform/
    modules/
      vpc/
      eks/
      ecr/
      iam/
    envs/
      dev/
      staging/
      prod/
  helm/
    platform-app/
  gitops/
    argocd/
    environments/
      dev/
      staging/
      prod/
  monitoring/
    prometheus/
    grafana/
    alertmanager/
    loki/
    observability/
    rbac/
    secrets/
  security/
    trivy/
    sonarqube/
    checkov/
  scripts/
  onprem/
    Vagrantfile
    versions.env
    config/
    ansible/
    scripts/
    docs/
```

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

Before using real AWS ECR, test the image build/push/pull mechanics locally:

```bash
make localstack-ecr-smoke
```

This starts:

- LocalStack on `http://localhost.localstack.cloud:4566`
- A local Docker registry on `localhost:5000`

The smoke test builds the Spring Boot image, pushes it to the local registry, verifies the tag, and pulls it back. It exercises a local image lifecycle without real AWS credentials; it does not validate the GitLab image scan or ECR push jobs.

LocalStack Community does not expose the full ECR API. If you have a LocalStack token with ECR support, API mode is wired:

```bash
export LOCALSTACK_AUTH_TOKEN="<localstack-token>"
make localstack-ecr-api-smoke
```

Stop LocalStack and the local registry:

```bash
make localstack-down
```

GitLab also includes a manual `localstack-image-pipeline` job that runs the same AWS-free image flow with Docker-in-Docker, LocalStack, and an internal registry service.

## Terraform and EKS

Terraform provisions environment-specific AWS infrastructure:

- VPC and subnets
- EKS cluster
- Managed node groups
- IAM/OIDC integration
- ECR repository
- Environment-specific variables for `dev`, `staging`, and `prod`
- Remote state placeholders through `backend.tf.example`

Prepare an environment:

```bash
cp terraform/envs/dev/backend.tf.example terraform/envs/dev/backend.tf
cp terraform/envs/dev/terraform.tfvars.example terraform/envs/dev/terraform.tfvars
```

Validate Terraform formatting and configuration without remote state:

```bash
terraform -chdir=terraform/envs/dev init -backend=false
terraform -chdir=terraform/envs/dev fmt
terraform -chdir=terraform/envs/dev validate
```

Run a plan only after AWS credentials are configured, because Terraform must read AWS provider data and remote account state:

```bash
terraform -chdir=terraform/envs/dev plan
```

Apply only after confirming AWS cost and IAM permissions:

```bash
terraform -chdir=terraform/envs/dev apply
aws eks update-kubeconfig --region us-east-1 --name platform-dev-eks
```

Repeat with `staging` and `prod` when ready. Production defaults may create AWS costs through EKS, NAT gateways, load balancers, EBS volumes, and ECR storage.

## CI/CD

### Pipeline Flow

1. Developer pushes code to Git.
2. Jenkins or GitLab CI checks out the repository.
3. Maven static checks, tests, and package stages run.
4. SonarQube quality gate runs when configured.
5. Trivy scans the repository filesystem.
6. Docker builds an immutable image tag.
7. Trivy scans the image.
8. CI pushes the image to ECR when AWS variables are configured.
9. Helm lint and template validation run.
10. CI updates GitOps values for the selected environment.
11. Argo CD reconciles the cluster from Git.

### GitLab CI

The root `.gitlab-ci.yml` includes `ci/gitlab-ci.yml`.

Configure these variables for real AWS/ECR promotion:

```text
AWS_ACCOUNT_ID
AWS_ACCESS_KEY_ID
AWS_SECRET_ACCESS_KEY
AWS_REGION
ECR_REPOSITORY
SONAR_HOST_URL
SONAR_TOKEN
GITLAB_TOKEN
```

If AWS variables are absent, AWS-dependent jobs are skipped while local validation jobs can still pass. This keeps the project useful as a portfolio repo before cloud credentials are configured.

Useful GitLab jobs:

- `monitoring-rules-validate`: validates PrometheusRule CRD syntax through the project helper.
- `docker-build`, `trivy-image`, and `docker-push`: build, scan, and then push the image only on a protected `release-vX.Y.Z` tag; `docker-push` is manual and requires the AWS variables above.
- `localstack-image-pipeline`: manual AWS-free image build/push/pull test.
- `helm-validate`: validates the app chart.
- `monitoring-helm-validate`: renders Prometheus and Loki chart values.
- `gitops-update`: manual job on a protected release tag that proposes a Draft GitOps promotion merge request; it does not update `main` directly.

### GitHub Actions

`.github/workflows/ci.yml` mirrors the validation jobs for the GitHub copy of this repository: Maven Checkstyle and unit tests, Terraform validation for all four roots, Helm lint/template, Prometheus rule validation with the observability unit tests, and the Trivy filesystem scan using the same pinned image as GitLab CI. Release-only jobs (ECR push, GitOps promotion, SonarQube Quality Gate) are not reproduced there.

### Jenkins

Create these Jenkins credentials or replace the IDs in `ci/Jenkinsfile`:

- `aws-jenkins-credentials`: AWS access key with ECR push and optional Terraform permissions.
- `gitops-repo-token`: username/password or token that can push to the GitOps repository.
- `sonarqube`: SonarQube server configuration in Jenkins global settings.

Required Jenkins tools/plugins:

- JDK 17 named `jdk17`
- Maven named `maven3`
- Docker Pipeline
- SonarQube Scanner
- Pipeline AWS Steps or AWS Credentials Binding
- Credentials Binding

Run with `TARGET_ENV=dev` first. Use manual promotion for `staging` and `prod`.

## GitOps with Argo CD

Install Argo CD:

```bash
kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
helm repo add argo https://argoproj.github.io/argo-helm
helm upgrade --install argocd argo/argo-cd --namespace argocd --wait
```

Validate the Git repository URL before applying applications:

```bash
git ls-remote https://github.com/mostafaeldefrawy28/production-eks-devsecops-platform.git HEAD
```

For public repositories, apply the environment apps:

```bash
kubectl apply -f gitops/argocd/app-dev.yaml
kubectl apply -f gitops/argocd/app-staging.yaml
kubectl apply -f gitops/argocd/app-prod.yaml
```

Optional monitoring GitOps applications are also included:

```bash
kubectl apply -f gitops/argocd/monitoring-dev.yaml
kubectl apply -f gitops/argocd/monitoring-staging.yaml
kubectl apply -f gitops/argocd/monitoring-prod.yaml
```

For private repositories, add credentials to Argo CD first:

```bash
kubectl -n argocd create secret generic repo-production-platform \
  --from-literal=type=git \
  --from-literal=url=https://github.com/mostafaeldefrawy28/production-eks-devsecops-platform.git \
  --from-literal=username=<gitlab-username> \
  --from-literal=password=<gitlab-token> \
  --dry-run=client -o yaml | kubectl label -f - argocd.argoproj.io/secret-type=repository --local -o yaml | kubectl apply -f -
```

For Minikube or local Kubernetes validation, apply the local override app:

```bash
kubectl apply -f gitops/argocd/app-dev-local.yaml
kubectl get application platform-app-dev -n argocd
```

The local app keeps `platform-app:local`, disables ALB ingress, disables autoscaling, and uses one replica.

## Helm Deployment

Direct Helm deployment is useful for local validation and non-production checks:

```bash
helm lint helm/platform-app -f gitops/environments/dev/app-values.yaml
helm template platform-app-dev helm/platform-app \
  -f gitops/environments/dev/app-values.yaml \
  --namespace platform-dev
```

Install to Minikube with the locally built image:

```bash
make docker-build
minikube image load platform-app:local

kubectl create namespace platform-dev --dry-run=client -o yaml | kubectl apply -f -
kubectl label namespace platform-dev platform.example.com/environment=dev --overwrite

helm upgrade --install platform-app helm/platform-app \
  --namespace platform-dev \
  --values gitops/environments/dev/app-values.yaml \
  --set namespace.create=false \
  --set image.repository=platform-app \
  --set image.tag=local \
  --set image.pullPolicy=IfNotPresent \
  --set ingress.enabled=false \
  --set autoscaling.enabled=false \
  --set replicaCount=1 \
  --timeout 300s \
  --wait
```

Open the service locally:

```bash
kubectl port-forward -n platform-dev svc/platform-app 18081:80
```

Then open:

```text
http://127.0.0.1:18081
```

## Kubernetes Production Controls

The Helm chart includes:

- Namespace separation for `dev`, `staging`, and `prod`
- Readiness and liveness probes using Spring Boot Actuator
- Resource requests and limits
- HPA on CPU and memory
- PodDisruptionBudget
- ServiceAccount and scoped RBAC
- ConfigMap and Secret templates with placeholders
- Ingress with TLS and ACM certificate placeholders
- RollingUpdate strategy
- Non-root pod and container security contexts
- Immutable tag workflow with controlled image pull policy
- ServiceMonitor support for Prometheus scraping

## Monitoring and Logging

The monitoring stack is based on kube-prometheus-stack plus optional Loki/Promtail.

### What Was Improved

The monitoring integration strengthened the original platform with:

- Hardened namespace, RBAC, NetworkPolicies, and quotas
- Production-style Prometheus values with retention, resources, and HA-ready settings
- Expanded alert rules for app, pod, node, storage, and observability health
- Loki/Promtail values with retention and Kubernetes metadata enrichment
- Monitoring-of-monitoring resources for Prometheus, Alertmanager, Grafana, Loki, and Promtail
- CI validation for YAML, PrometheusRule manifests, and monitoring Helm rendering

### Monitoring Artifacts

```text
monitoring/
  rbac/00-rbac-prometheus.yaml
  secrets/README.md
  prometheus/kube-prometheus-stack-values.yaml
  prometheus/values-local.yaml
  prometheus/values-dev.yaml
  prometheus/values-staging.yaml
  prometheus/values-prod.yaml
  prometheus/rules-platform-app.yaml
  loki/loki-stack-values.yaml
  loki/values-dev.yaml
  loki/values-staging.yaml
  loki/values-prod.yaml
  observability/01-observability-stack-monitoring.yaml
  grafana/platform-app-dashboard.json
  grafana/kustomization.yaml
  grafana/README.md
```

### Prerequisites

```bash
helm version --short
kubectl config current-context
kubectl cluster-info
```

If `kubectl cluster-info` shows `connection refused` to `127.0.0.1:<port>`, your Kubernetes context is stopped or stale. Start Minikube or switch to a reachable EKS cluster.

For Minikube:

```bash
minikube start
kubectl config use-context minikube
kubectl cluster-info
```

For EKS:

```bash
aws eks update-kubeconfig --region us-east-1 --name platform-prod-eks
kubectl cluster-info
```

Do not use `--validate=false` as a workaround for an unreachable cluster. `kubectl apply` still needs a live API server.

### Deploy Monitoring Foundation

```bash
kubectl apply -f monitoring/rbac/00-rbac-prometheus.yaml
kubectl apply -k monitoring/grafana
```

Before installing the monitoring Helm release, create `grafana-admin-credentials` from a password file outside this repository as described in [monitoring/secrets/README.md](monitoring/secrets/README.md). The current deployment files no longer supply a Grafana administrator password; review and rotate any value that may have been used from Git history.

Verify:

```bash
kubectl get namespace monitoring -o yaml | grep pod-security || true
kubectl get secret grafana-admin-credentials -n monitoring
kubectl get resourcequota -n monitoring
kubectl get networkpolicy -n monitoring
```

### Install Helm Repositories

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update
helm repo list | grep -E "prometheus|grafana"
```

### Deploy Prometheus Stack

For local Minikube/workstation validation:

```bash
export HELM_TIMEOUT=600s

helm upgrade --install kube-prometheus-stack \
  prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace \
  --values monitoring/prometheus/kube-prometheus-stack-values.yaml \
  --values monitoring/prometheus/values-local.yaml \
  --timeout ${HELM_TIMEOUT} \
  --wait
```

For EKS:

```bash
export ENVIRONMENT=prod
export HELM_TIMEOUT=600s

helm upgrade --install kube-prometheus-stack \
  prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace \
  --values monitoring/prometheus/kube-prometheus-stack-values.yaml \
  --values monitoring/prometheus/values-${ENVIRONMENT}.yaml \
  --timeout ${HELM_TIMEOUT} \
  --wait
```

Use `values-local.yaml` for Minikube because the EKS values expect AWS storage classes such as `gp3`. Local values also disable node-exporter because Minikube Pod Security can block its host namespace and hostPath requirements. Keep node-exporter enabled in EKS environments.

If a previous Helm install was interrupted and the release is `failed`, rerun the same `helm upgrade --install` command and let `--wait` finish.

Verify:

```bash
helm status kube-prometheus-stack -n monitoring
kubectl rollout status statefulset/prometheus-kube-prometheus-stack-prometheus -n monitoring --timeout=5m
kubectl rollout status deployment/kube-prometheus-stack-grafana -n monitoring --timeout=5m
kubectl rollout status statefulset/alertmanager-kube-prometheus-stack-alertmanager -n monitoring --timeout=5m
```

### Apply Alert Rules and ServiceMonitors

```bash
kubectl apply -f monitoring/prometheus/rules-platform-app.yaml
kubectl apply -f monitoring/observability/01-observability-stack-monitoring.yaml

kubectl get prometheusrules -n monitoring
kubectl get servicemonitor -n monitoring
```

Validate PrometheusRule manifests locally:

```bash
./scripts/check-prometheus-rules.py \
  monitoring/prometheus/rules-platform-app.yaml \
  monitoring/observability/01-observability-stack-monitoring.yaml
```

The rules cover:

- Pod crash looping
- High CPU and memory
- HTTP 5xx errors
- Deployment replica mismatch
- Application endpoint down
- Node health
- PVC capacity
- Prometheus, Alertmanager, Grafana, Loki, and Promtail health

### Deploy Loki and Promtail

For local Minikube/workstation validation:

```bash
export HELM_TIMEOUT=600s

helm upgrade --install loki-stack \
  grafana/loki-stack \
  --namespace monitoring \
  --values monitoring/loki/loki-stack-values.yaml \
  --values monitoring/loki/values-dev.yaml \
  --set loki.persistence.storageClassName=standard \
  --timeout ${HELM_TIMEOUT} \
  --wait
```

For EKS:

```bash
export ENVIRONMENT=prod
export HELM_TIMEOUT=600s

helm upgrade --install loki-stack \
  grafana/loki-stack \
  --namespace monitoring \
  --values monitoring/loki/loki-stack-values.yaml \
  --values monitoring/loki/values-${ENVIRONMENT}.yaml \
  --timeout ${HELM_TIMEOUT} \
  --wait
```

Verify:

```bash
kubectl rollout status statefulset/loki-stack -n monitoring --timeout=5m
kubectl rollout status daemonset/loki-stack-promtail -n monitoring --timeout=5m
kubectl logs -n monitoring -l app.kubernetes.io/name=promtail --tail=20
```

### Access Dashboards

Grafana:

```bash
kubectl port-forward -n monitoring svc/kube-prometheus-stack-grafana 3000:80
```

Sign in with the credentials supplied when the Secret was created. Do not print the administrator password in shell output or CI logs.

Open:

```text
http://localhost:3000
```

Prometheus:

```bash
kubectl port-forward -n monitoring svc/kube-prometheus-stack-prometheus 9090:9090
```

Open:

```text
http://localhost:9090/targets
```

Alertmanager:

```bash
kubectl port-forward -n monitoring svc/alertmanager-operated 9093:9093
```

Open:

```text
http://localhost:9093
```

The application dashboard is provisioned from `monitoring/grafana/platform-app-dashboard.json` by a labeled ConfigMap generated through Kustomize. Grafana's sidecar discovers it automatically:

```bash
kubectl apply -k monitoring/grafana
kubectl get configmap platform-app-grafana-dashboard -n monitoring
```

See [monitoring/grafana/README.md](monitoring/grafana/README.md) for validation and rollback.

### Monitoring Success Criteria

The monitoring stack is ready when:

- Monitoring namespace, RBAC, quotas, and NetworkPolicies exist
- Prometheus, Alertmanager, and Grafana pods are Ready
- PrometheusRules load without syntax errors
- ServiceMonitors exist for app and observability components
- Prometheus targets show active scrape targets
- Loki receives logs from Promtail
- Grafana dashboards show application and cluster data
- GitLab monitoring validation jobs pass

### Storage and Cost Notes

Typical production storage profile:

| Component | Size | Type |
| --- | ---: | --- |
| Prometheus TSDB | 50Gi | EBS gp3 |
| Loki chunks | 50Gi | EBS gp3 |
| Grafana DB | 10Gi | EBS gp3 |

Costs vary by region and retention settings. For production cost reduction, consider S3-backed Loki storage and right-sized Prometheus retention.

## Security and DevSecOps

### Scanning

Filesystem scan:

```bash
trivy fs --config security/trivy/trivy.yaml .
```

Image scan:

```bash
trivy image --severity HIGH,CRITICAL --ignore-unfixed \
  123456789012.dkr.ecr.us-east-1.amazonaws.com/platform-app:dev-1-a1b2c3d4
```

Terraform and Kubernetes IaC scan:

```bash
checkov --config-file security/checkov/checkov.yaml
```

SonarQube properties are in `security/sonarqube/sonar-project.properties`. Jenkins and GitLab can run Maven Sonar analysis when Sonar variables are configured.

### Secret Management

No real secrets are committed. For production, replace placeholder Helm Secret templates with one of:

- AWS Secrets Manager plus External Secrets Operator
- Sealed Secrets
- Argo CD Vault Plugin
- EKS Pod Identity or IRSA for app-to-AWS access

Store CI secrets in Jenkins credentials or GitLab protected variables.

### Image Tagging

CI uses immutable tags:

```text
<environment>-<build-number>-<git-short-sha>
```

Examples:

- `dev-42-a1b2c3d4`
- `staging-43-a1b2c3d4`
- `prod-44-a1b2c3d4`

ECR lifecycle rules remove untagged images and retain release-style tags.

## Environment Promotion

- `dev`: automatic or low-friction GitOps values update from CI.
- `staging`: manual approval, then GitOps values update.
- `prod`: manual approval, GitOps values update, then Argo CD reconciliation.

Promotion is a Git commit to `gitops/environments/<env>/app-values.yaml`, giving audit history and rollback through `git revert`.

## Validation Commands

Run all portable checks:

```bash
./scripts/validate-phase0.sh
./scripts/validate.sh
```

Run key checks individually:

```bash
terraform fmt -recursive terraform
terraform -chdir=terraform/envs/dev init -backend=false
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

### GitLab `No module named yaml`

Use `python -m pip install --no-cache-dir PyYAML` in Python-based jobs. Alpine `py3-yaml` may install for the system Python while the `python:3.12-alpine` image uses `/usr/local` Python.

### GitLab AWS CLI `pyexpat` Error

If `docker:27.3.1` fails with an XML symbol error, update `libexpat` before installing `aws-cli`:

```bash
apk update
apk upgrade --no-cache libexpat
apk add --no-cache aws-cli
```

### Argo CD `Repository not found`

Validate the repo:

```bash
git ls-remote https://github.com/mostafaeldefrawy28/production-eks-devsecops-platform.git HEAD
```

If the repository is private, add Argo CD repository credentials before applying applications.

### Kubernetes API `connection refused`

Check your context:

```bash
kubectl config current-context
kubectl cluster-info
```

Start Minikube or refresh EKS kubeconfig:

```bash
minikube start
# or
aws eks update-kubeconfig --region us-east-1 --name platform-prod-eks
```

### Helm Install Was Interrupted

Check release state:

```bash
helm status kube-prometheus-stack -n monitoring
```

Rerun the same `helm upgrade --install` command and let `--wait` finish.

### Prometheus Not Scraping Targets

```bash
kubectl get servicemonitor -n monitoring
kubectl get endpoints -A | grep platform-app
kubectl port-forward -n monitoring svc/kube-prometheus-stack-prometheus 9090:9090
```

Then check:

```text
http://localhost:9090/targets
```

### Promtail Not Collecting Logs

```bash
kubectl get daemonset -n monitoring
kubectl logs -n monitoring -l app.kubernetes.io/name=promtail --tail=50
kubectl port-forward -n monitoring svc/loki 3100:3100
```

### Alerts Not Firing

```bash
kubectl get prometheusrules -n monitoring
kubectl describe prometheusrule platform-app-rules -n monitoring
```

Test PromQL expressions in:

```text
http://localhost:9090/graph
```

### Useful Operational Commands

```bash
kubectl get pods -n monitoring
kubectl get pvc -n monitoring
kubectl get events -n monitoring --sort-by='.lastTimestamp'
kubectl top pod -n monitoring
kubectl logs -n monitoring <pod-name> --tail=50
```

## Cleanup

Stop local Docker resources:

```bash
make docker-stop APP_PORT=18080
make localstack-down
```

Destroy a Terraform test environment only when you intentionally want to remove AWS resources:

```bash
CONFIRM_DESTROY=true ./scripts/cleanup.sh dev
```

Also check for leftover AWS load balancers, EBS volumes, ECR images, Route53 records, and NAT gateways if resources were created outside Terraform.

## Screenshots

Recommended portfolio screenshots:

- GitLab or Jenkins successful pipeline
- SonarQube quality gate
- Trivy scan result
- LocalStack image pipeline job
- Argo CD app health
- Grafana dashboard
- Prometheus targets
- EKS workloads and ALB endpoint

Place screenshots in:

```text
docs/screenshots/
```

## CV Bullets

Use the three [evidence-based CV bullets](docs/portfolio-case-study.md#evidence-based-cv-bullets), not a claim of deployed AWS EKS or a completed release. They distinguish locally validated Terraform, tested CI gate definitions, and Prometheus rule syntax from unverified AWS, Jenkins, SonarQube and GitOps runtime.
