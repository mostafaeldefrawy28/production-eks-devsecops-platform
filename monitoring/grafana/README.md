# Grafana Dashboard Provisioning

`platform-app-dashboard.json` is the source of truth for the application dashboard. Kustomize generates a ConfigMap labeled `grafana_dashboard: "1"`, which the enabled kube-prometheus-stack Grafana sidecar discovers.

## Render and Validate

```bash
python3 -m json.tool monitoring/grafana/platform-app-dashboard.json >/dev/null
kubectl kustomize monitoring/grafana
./scripts/validate-phase0.sh
```

These commands are client-side and do not require a running cluster.

## Deploy

```bash
kubectl apply -k monitoring/grafana
kubectl get configmap platform-app-grafana-dashboard -n monitoring
```

The dev, staging, and prod monitoring Argo CD Applications also include this Kustomize path, so GitOps is the preferred deployment path.

## Success Criteria

- The generated resource is a ConfigMap in namespace `monitoring`.
- It has label `grafana_dashboard: "1"`.
- It contains `platform-app-dashboard.json`.
- Grafana shows “Production EKS Platform App” without manual import.

## Rollback

```bash
kubectl delete -k monitoring/grafana
```

If Argo CD manages the monitoring application, remove or revert the dashboard source in Git first; otherwise self-heal will recreate the ConfigMap.

## Screenshot Evidence

Capture the ConfigMap in the cluster and the automatically loaded dashboard with real request, error, replica, and restart data.
