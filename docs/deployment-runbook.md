# Deployment and operations runbook

Run the commands from the repository root. These are setup and operational procedures; AWS EKS deployment, protected-tag release and end-to-end observability runtime remain unverified. Terraform apply and cleanup require deliberate authorization and incur potential cloud costs. Use the [safe local quickstart](portfolio-quickstart.md) and [runtime backlog](runtime-validation-backlog.md) before attempting live deployment.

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
terraform -chdir=terraform/envs/dev init -backend=false -input=false -lockfile=readonly
terraform -chdir=terraform/envs/dev fmt -check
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
