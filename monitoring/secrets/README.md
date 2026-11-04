# Grafana administrator Secret

The Helm values reference an existing Kubernetes Secret named `grafana-admin-credentials` in the `monitoring` namespace. The required keys are `admin-user` and `admin-password`. The current deployment files do not contain a Secret manifest; the old manifest remains recoverable from Git history until a separate history-cleanup decision is made.

Before installing kube-prometheus-stack, create a password file outside the repository using your approved secret-management process. Keep it readable only by you and do not include it in Git, screenshots, shell history, or CI logs. Then, in an authorized Kubernetes environment, run:

```bash
kubectl create namespace monitoring --dry-run=client -o yaml | kubectl apply -f -
kubectl create secret generic grafana-admin-credentials \
  --namespace monitoring \
  --from-literal=admin-user=admin \
  --from-file=admin-password=/absolute/path/outside/repository/grafana-admin-password
kubectl get secret grafana-admin-credentials --namespace monitoring
```

The last command checks existence without displaying either value. Do not run these commands merely to validate the repository; they require an intended cluster and authorization. If the previously tracked password was ever used, rotate it before publishing or deploying: deleting the manifest from the current tree does not remove it from Git history.

## Current publication gate

The owner reports unknown or potentially active use of the historical credential.
Treat it as compromised. No active Grafana instance could be reached locally;
rotation was not performed or verified. A full available history check found a
second copy in an older `docs/security.md`, so deleting this manifest path alone
would be incomplete. See the [rotation/history/publication handoff](../../docs/security-publication-handoff.md).
No value is included in that handoff. Do not claim clean history or publish while
this credential gate remains unresolved.
