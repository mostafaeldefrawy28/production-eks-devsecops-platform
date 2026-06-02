# Production EKS DevSecOps Platform with GitOps and Observability

Production-style DevSecOps portfolio project that consolidates the strongest ideas from the referenced DevOps projects into one coherent AWS EKS platform:

- Project 30 inspired the Jenkins, SonarQube, Trivy, EKS, Prometheus, Grafana, and Terraform delivery flow.
- Project 18 inspired the Java/Spring Boot, Maven, Docker, Jenkins, Helm, and Argo CD GitOps flow.
- Project 36 inspired the EKS/VPC/OIDC, ALB ingress, TLS, RBAC, HPA, Secrets, ConfigMaps, and Kubernetes production controls.

This repository is intentionally refactored into a standalone platform project. It is not a copy of the source tutorials.

## Architecture Overview

```mermaid
flowchart LR
  dev[Developer] --> git[Git Repository]
  git --> jenkins[Jenkins or GitLab CI]
  jenkins --> tests[Lint, Unit Tests, Maven Package]
  tests --> sonar[SonarQube Quality Gate]
  sonar --> trivy[Trivy FS and Image Scans]
  trivy --> docker[Docker Build]
  docker --> ecr[Amazon ECR]
  jenkins --> gitops[Update GitOps Values]
  gitops --> git
  git --> argocd[Argo CD]
  argocd --> eks[AWS EKS]
  terraform[Terraform] --> vpc[VPC, Subnets, IAM/OIDC, ECR]
  terraform --> eks
  eks --> app[Spring Boot App via Helm]
  eks --> alb[AWS Load Balancer Controller]
  alb --> users[Users]
  eks --> prometheus[Prometheus]
  prometheus --> grafana[Grafana]
  prometheus --> alertmanager[Alertmanager]
  eks --> loki[Loki and Promtail]
```

## Tools Used

Terraform, AWS EKS, ECR, IAM/OIDC, Helm, Argo CD, Jenkins, GitLab CI, Docker, Maven, Spring Boot, SonarQube, Trivy, Checkov, Prometheus, Grafana, Alertmanager, Loki, Promtail, Kubernetes HPA/PDB/RBAC/Ingress.

## Local App Smoke Test

Run the Spring Boot demo app locally in a detached Docker container and keep it available in your browser:

```bash
make docker-web APP_PORT=18080
```

Open:

```text
http://127.0.0.1:18080
```

Stop it when you are done:

```bash
make docker-stop
```

For API-only validation, use:

```bash
make docker-run APP_PORT=18080
make docker-smoke APP_PORT=18080
```

Run `make docker-stop APP_PORT=18080` only after you finish viewing the app. Use `make docker-logs` only when you want to watch logs interactively.

## Repository Structure

```text
production-eks-devsecops-platform/
  README.md
  CV-BULLETS.md
  Makefile
  .env.example
  app/
    Dockerfile
    pom.xml
    src/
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
  ci/
    Jenkinsfile
    gitlab-ci.yml
  monitoring/
    prometheus/
    grafana/
    alertmanager/
    loki/
  security/
    trivy/
    sonarqube/
    checkov/
  scripts/
```

## CI/CD Flow

1. Developer pushes code to Git.
2. Jenkins or GitLab CI checks out the repository.
3. Maven static checks, unit tests, and package stages run for the Spring Boot app.
4. SonarQube analysis runs and the quality gate blocks unsafe builds.
5. Trivy scans the repository filesystem.
6. Docker builds an immutable image tag such as `dev-42-a1b2c3d4`.
7. Trivy scans the built image.
8. CI authenticates to Amazon ECR and pushes the image.
9. Helm lint and template validation run against the target environment values.
10. CI updates only the GitOps values file for the selected environment.
11. Argo CD reconciles the Kubernetes cluster from Git.

Production is not deployed with direct `kubectl apply` from CI. CI changes Git; Argo CD changes the cluster.

## Terraform Deployment

Review and replace placeholders first:

```bash
cp terraform/envs/dev/backend.tf.example terraform/envs/dev/backend.tf
cp terraform/envs/dev/terraform.tfvars.example terraform/envs/dev/terraform.tfvars
```

For local validation without remote state:

```bash
terraform -chdir=terraform/envs/dev init -backend=false
terraform -chdir=terraform/envs/dev fmt
terraform -chdir=terraform/envs/dev validate
terraform -chdir=terraform/envs/dev plan
```

Apply only after confirming AWS cost and IAM permissions:

```bash
terraform -chdir=terraform/envs/dev apply
aws eks update-kubeconfig --region us-east-1 --name platform-dev-eks
```

Repeat with `staging` and `prod` when ready. Production defaults use more nodes and one NAT gateway per AZ unless changed.

## Jenkins Setup

Create these Jenkins credentials or replace the IDs in [ci/Jenkinsfile](ci/Jenkinsfile):

- `aws-jenkins-credentials`: AWS access key with ECR push and optional Terraform permissions.
- `gitops-repo-token`: username/password or token that can push to the GitOps repository.
- `sonarqube`: SonarQube server configuration in Jenkins global settings.

Required tools/plugins:

- JDK 17 named `jdk17`
- Maven named `maven3`
- Docker Pipeline
- SonarQube Scanner
- Pipeline AWS Steps or AWS Credentials Binding
- Credentials Binding

Run a pipeline with `TARGET_ENV=dev` first. `staging` and `prod` include a manual promotion approval before GitOps values are changed.

## GitLab CI

The root [.gitlab-ci.yml](.gitlab-ci.yml) includes [ci/gitlab-ci.yml](ci/gitlab-ci.yml). Configure these CI/CD variables:

- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`
- `AWS_REGION`
- `AWS_ACCOUNT_ID`
- `ECR_REPOSITORY`
- `SONAR_HOST_URL`
- `SONAR_TOKEN`
- `GITLAB_TOKEN`

The `gitops-update` job is manual on `main`.

## LocalStack Image Pipeline Test

You can test the image build/push/pull flow without real AWS credentials:

```bash
make localstack-ecr-smoke
```

This starts LocalStack for local AWS-style preflight checks and a local Docker registry on `localhost:5000`, then builds, pushes, verifies, and pulls the app image. This is the AWS-free smoke test for the `docker-build-push` flow.

LocalStack ECR API mode is also wired for teams with a LocalStack token that includes ECR support:

```bash
export LOCALSTACK_AUTH_TOKEN="<localstack-token>"
make localstack-ecr-api-smoke
```

Stop the local stack when finished:

```bash
make localstack-down
```

GitLab also includes a manual `localstack-image-pipeline` job that exercises the same AWS-free image flow with Docker-in-Docker, LocalStack, and an internal registry service.

## Argo CD Setup

Install Argo CD:

```bash
kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
helm repo add argo https://argoproj.github.io/argo-helm
helm upgrade --install argocd argo/argo-cd --namespace argocd --wait
```

Replace the placeholder repo URL in:

- [gitops/argocd/app-dev.yaml](gitops/argocd/app-dev.yaml)
- [gitops/argocd/app-staging.yaml](gitops/argocd/app-staging.yaml)
- [gitops/argocd/app-prod.yaml](gitops/argocd/app-prod.yaml)

Apply the applications:

```bash
kubectl apply -f gitops/argocd/app-dev.yaml
kubectl apply -f gitops/argocd/app-staging.yaml
kubectl apply -f gitops/argocd/app-prod.yaml
```

## Helm Deployment

Direct Helm deployment is useful for local validation and non-production testing:

```bash
helm lint helm/platform-app -f helm/platform-app/values-dev.yaml
helm template platform-app-dev helm/platform-app -f helm/platform-app/values-dev.yaml --namespace platform-dev
helm upgrade --install platform-app helm/platform-app -f helm/platform-app/values-dev.yaml --namespace platform-dev --create-namespace
```

## Kubernetes Production Controls

The Helm chart includes:

- Readiness and liveness probes using Spring Boot Actuator.
- Resource requests and limits.
- HPA on CPU and memory.
- PodDisruptionBudget.
- ServiceAccount with scoped RBAC.
- ConfigMap and Secret templates with replaceable placeholders.
- ALB Ingress with TLS and ACM certificate placeholder.
- RollingUpdate strategy with `maxUnavailable: 0`.
- Environment namespace separation.
- Non-root container and pod security contexts.
- `IfNotPresent` image pull policy with immutable tags.

## Monitoring Setup

Install kube-prometheus-stack:

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
kubectl create namespace monitoring --dry-run=client -o yaml | kubectl apply -f -
kubectl apply -f monitoring/secrets/grafana-admin-secret.yaml
helm upgrade --install kube-prometheus-stack prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  -f monitoring/prometheus/kube-prometheus-stack-values.yaml \
  -f monitoring/prometheus/values-local.yaml
kubectl apply -f monitoring/prometheus/rules-platform-app.yaml
kubectl apply -f monitoring/observability/01-observability-stack-monitoring.yaml
```

For EKS, use `-f monitoring/prometheus/values-dev.yaml`, `values-staging.yaml`, or `values-prod.yaml` instead of `values-local.yaml`.

Included alert examples cover pod crash looping, high CPU, high memory, HTTP 5xx errors, deployment replica mismatch, and application endpoint down. A Grafana dashboard example is in [monitoring/grafana/platform-app-dashboard.json](monitoring/grafana/platform-app-dashboard.json).

Optional centralized logging:

```bash
helm repo add grafana https://grafana.github.io/helm-charts
helm upgrade --install loki grafana/loki-stack --namespace monitoring -f monitoring/loki/loki-stack-values.yaml
```

PrometheusRule files are Kubernetes CRDs, so validate them with the bundled extractor rather than direct `promtool check rules`:

```bash
./scripts/check-prometheus-rules.py monitoring/prometheus/rules-platform-app.yaml monitoring/observability/01-observability-stack-monitoring.yaml
```

## Security Scanning

Filesystem scan:

```bash
trivy fs --config security/trivy/trivy.yaml .
```

Image scan:

```bash
trivy image --severity HIGH,CRITICAL --ignore-unfixed 123456789012.dkr.ecr.us-east-1.amazonaws.com/platform-app:dev-1-a1b2c3d4
```

Terraform and Kubernetes IaC scan:

```bash
checkov --config-file security/checkov/checkov.yaml
```

SonarQube properties are in [security/sonarqube/sonar-project.properties](security/sonarqube/sonar-project.properties). The Jenkinsfile uses Maven Sonar analysis directly.

## Secret Management

No real secrets are committed. For real deployments, replace the Helm Secret template with one of:

- AWS Secrets Manager plus External Secrets Operator.
- Sealed Secrets.
- Argo CD Vault Plugin.
- EKS Pod Identity or IRSA for app-to-AWS access.

Store CI secrets in Jenkins or GitLab protected variables, not in Git.

## Image Tagging Strategy

CI uses immutable tags:

```text
<environment>-<build-number>-<git-short-sha>
```

Examples:

- `dev-42-a1b2c3d4`
- `staging-43-a1b2c3d4`
- `prod-44-a1b2c3d4`

ECR lifecycle rules remove untagged images and retain the latest release-style tags.

## Environment Promotion

- `dev`: automatic GitOps values update from CI.
- `staging`: manual CI approval, then GitOps values update.
- `prod`: manual CI approval, then GitOps values update and Argo CD reconciliation.

Promotion is a Git commit to `gitops/environments/<env>/app-values.yaml`, which gives audit history and rollback through Git revert.

## Validation Commands

```bash
terraform fmt -recursive terraform
terraform -chdir=terraform/envs/dev init -backend=false
terraform -chdir=terraform/envs/dev validate
helm lint helm/platform-app -f gitops/environments/dev/app-values.yaml
helm template platform-app-dev helm/platform-app -f gitops/environments/dev/app-values.yaml --namespace platform-dev
kubectl apply --dry-run=client --validate=false -f rendered/
./scripts/check-prometheus-rules.py monitoring/prometheus/rules-platform-app.yaml monitoring/observability/01-observability-stack-monitoring.yaml
trivy fs --config security/trivy/trivy.yaml .
```

Or run the bundled script:

```bash
./scripts/validate.sh
```

`kubectl --dry-run=client` still performs API discovery with recent kubectl versions, so run it after your kubeconfig points to a reachable cluster.

## Cleanup

AWS EKS, NAT gateways, load balancers, and persistent volumes can create cost. Destroy test environments when finished:

```bash
CONFIRM_DESTROY=true ./scripts/cleanup.sh dev
```

Also delete leftover AWS load balancers, EBS volumes, ECR images, and Route53 records if they were created outside Terraform.

## Screenshots

Place portfolio screenshots in [docs/screenshots](docs/screenshots):

- Jenkins or GitLab CI successful pipeline.
- SonarQube quality gate.
- Trivy scan result.
- Argo CD application health.
- Grafana dashboard.
- EKS workloads and ALB endpoint.

## CV Bullets

Use [CV-BULLETS.md](CV-BULLETS.md) for a short resume-ready version of the project.
