# Monitoring and logging runbook

These instructions describe the intended monitoring stack. The Helm templates and rules have static validation coverage; cluster installation, real scraping, alert delivery, and log collection still require runtime evidence. Run commands from the repository root. See [monitoring overview](monitoring.md), [Grafana dashboard provisioning](../monitoring/grafana/README.md) and the [Promtail-to-Alloy migration](promtail-to-alloy.md).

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

Before installing the monitoring Helm release, create `grafana-admin-credentials` from a password file outside this repository as described in [monitoring/secrets/README.md](../monitoring/secrets/README.md). The current deployment files no longer supply a Grafana administrator password; review and rotate any value that may have been used from Git history.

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

See [monitoring/grafana/README.md](../monitoring/grafana/README.md) for validation and rollback.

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
