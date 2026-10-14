# Monitoring

The monitoring layer uses kube-prometheus-stack for Prometheus, Grafana, Alertmanager, kube-state-metrics, and node-exporter.

## Install

Before installing the chart, create `grafana-admin-credentials` in the `monitoring` namespace using the runtime-only procedure in [../monitoring/secrets/README.md](../monitoring/secrets/README.md). Current deployment files do not provide a password; review and rotate any value previously used from Git history.

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
kubectl create namespace monitoring --dry-run=client -o yaml | kubectl apply -f -
helm upgrade --install kube-prometheus-stack prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  -f monitoring/prometheus/kube-prometheus-stack-values.yaml
kubectl apply -f monitoring/prometheus/rules-platform-app.yaml
```

## Alerts

The included PrometheusRule covers:

- Pod crash looping.
- High CPU usage.
- High memory usage.
- HTTP 5xx errors.
- Deployment replica mismatch.
- Application endpoint down.

## Dashboard

`monitoring/grafana/platform-app-dashboard.json` is provisioned as code. The Kustomization in the same directory generates a ConfigMap labeled `grafana_dashboard: "1"`, and the enabled Grafana sidecar loads it automatically:

```bash
kubectl apply -k monitoring/grafana
kubectl get configmap platform-app-grafana-dashboard -n monitoring
```

The monitoring Argo CD Applications include this path for GitOps reconciliation. Validation and rollback are documented in [../monitoring/grafana/README.md](../monitoring/grafana/README.md).

## Logging

Loki and Promtail values are provided as an optional logging path:

```bash
helm repo add grafana https://grafana.github.io/helm-charts
helm upgrade --install loki grafana/loki-stack --namespace monitoring -f monitoring/loki/loki-stack-values.yaml
```

Promtail remains the compatibility collector for the existing EKS implementation. All new on-prem logging uses Grafana Alloy. See [promtail-to-alloy.md](promtail-to-alloy.md) for the migration and rollback approach.
