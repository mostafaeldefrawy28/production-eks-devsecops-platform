# Monitoring

The monitoring layer uses kube-prometheus-stack for Prometheus, Grafana, Alertmanager, kube-state-metrics, and node-exporter.

## Install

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

Import `monitoring/grafana/platform-app-dashboard.json` into Grafana. In a real platform, store dashboards in ConfigMaps labeled `grafana_dashboard: "1"` and let the Grafana sidecar load them.

## Logging

Loki and Promtail values are provided as an optional logging path:

```bash
helm repo add grafana https://grafana.github.io/helm-charts
helm upgrade --install loki grafana/loki-stack --namespace monitoring -f monitoring/loki/loki-stack-values.yaml
```

