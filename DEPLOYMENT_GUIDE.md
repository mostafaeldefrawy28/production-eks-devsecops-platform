# 📦 MONITORING STACK INTEGRATION & DEPLOYMENT GUIDE
**Production EKS DevSecOps Platform - Complete Implementation**

**Last Updated**: May 24, 2026  
**Version**: 1.0.0  
**Status**: Ready for Implementation

---

## 🎯 OVERVIEW

This guide provides step-by-step instructions to integrate the Kubernetes Monitoring Stack into the Production EKS DevSecOps Platform, addressing all audit findings and providing production-grade observability.

### What This Achieves

✅ **Unified Monitoring**: Single source of truth for all observability components  
✅ **Production Security**: RBAC hardening, Pod Security Standards, NetworkPolicies  
✅ **Comprehensive Alerting**: Merged rules covering infrastructure and applications  
✅ **Log Aggregation**: Loki with Promtail for centralized logging  
✅ **Monitoring-of-Monitoring**: Self-monitoring observability stack  
✅ **CI/CD Integration**: Automated validation of monitoring configs  
✅ **High Availability**: HA configuration for all critical components  

---

## 📋 PRE-REQUISITES

### Requirements Checklist

- [ ] AWS EKS cluster (1.24+) running and accessible
- [ ] kubectl configured with cluster access
- [ ] Helm 3.12+ installed
- [ ] Python 3 with PyYAML available locally for PrometheusRule CRD validation
- [ ] kube-prometheus-stack Helm chart (prometheus-community repo)
- [ ] Loki-stack Helm chart (grafana repo)
- [ ] GitOps repository initialized (for ArgoCD)
- [ ] 50Gi+ persistent storage available (for Prometheus + Loki)

### Environment Variables

```bash
# Set these before deploying
export CLUSTER_NAME="production-eks"
export AWS_REGION="us-east-1"
export ENVIRONMENT="prod"
export NAMESPACE="monitoring"
export HELM_TIMEOUT="600s"
```

### Install Helm

Check whether Helm is available:

```bash
helm version --short
```

If you installed through Snap, Helm requires classic confinement:

```bash
sudo snap install helm --classic
```

Alternative official installer:

```bash
curl -fsSL https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash
```

If Helm exists in `~/.local/bin` but your shell cannot find it:

```bash
export PATH="$HOME/.local/bin:$PATH"
helm version --short
```

### Kubernetes Context Preflight

Only run the `kubectl apply` and Helm deployment commands after your Kubernetes API server is reachable.

Check your current context:

```bash
kubectl config current-context
kubectl cluster-info
```

If you see `connection refused` to `127.0.0.1:<port>`, your local Kubernetes context is stopped or stale. Start/select a real cluster first.

For local Minikube testing:

```bash
minikube start
kubectl config use-context minikube
kubectl cluster-info
```

For EKS after Terraform creates the cluster:

```bash
aws eks update-kubeconfig --region us-east-1 --name platform-prod-eks
kubectl cluster-info
```

Do not use `--validate=false` as a fix for an unreachable cluster. That only disables schema validation; `kubectl apply` still needs a live Kubernetes API server.

### Argo CD Repository Preflight

Argo CD must be able to reach the Git repository in each `repoURL`. A `ComparisonError` with `authentication required: Repository not found` means the URL is still a placeholder, the repository is private without credentials, or the branch name is wrong.

For this project, the Git remote used by Argo CD manifests is:

```text
https://gitlab.com/defo14/production-eks-devsecops-platform.git
```

Validate repository access before applying Argo applications:

```bash
git ls-remote https://gitlab.com/defo14/production-eks-devsecops-platform.git HEAD
```

For Minikube/local validation, apply the local override application. It uses the GitLab chart source but keeps the image as `platform-app:local` and disables ALB ingress:

```bash
kubectl apply -f gitops/argocd/app-dev-local.yaml
kubectl get application platform-app-dev -n argocd
```

For EKS/GitOps deployment, apply the normal environment app after pushing your latest files and replacing any remaining environment placeholders:

```bash
kubectl apply -f gitops/argocd/app-dev.yaml
```

If the repository is private, add credentials to Argo CD before applying applications:

```bash
kubectl -n argocd create secret generic repo-production-platform \
  --from-literal=type=git \
  --from-literal=url=https://gitlab.com/defo14/production-eks-devsecops-platform.git \
  --from-literal=username=<gitlab-username> \
  --from-literal=password=<gitlab-token> \
  --dry-run=client -o yaml | kubectl label -f - argocd.argoproj.io/secret-type=repository --local -o yaml | kubectl apply -f -
```

### Local Application Browser Test

Before deploying to EKS, verify that the demo Spring Boot application builds, serves its health endpoints, and stays available in your browser:

```bash
make docker-web APP_PORT=18080
```

Then open:

```text
http://127.0.0.1:18080
```

Stop it only after you finish viewing the page:

```bash
make docker-stop APP_PORT=18080
```

For API-only validation, run:

```bash
make docker-run APP_PORT=18080
make docker-smoke APP_PORT=18080
```

Do not run `make docker-stop` before opening the browser. Do not use foreground `docker run` in the same command block as `curl` checks. A foreground container keeps the terminal attached to application logs until you stop it with `Ctrl+C`.

### LocalStack Image Push Test

Before using real AWS ECR, test the image pipeline locally:

```bash
make localstack-ecr-smoke
```

This starts:

- LocalStack on `http://localhost.localstack.cloud:4566`
- A local Docker registry on `localhost:5000`

The smoke test builds the Spring Boot Docker image, pushes it to the local registry, verifies the tag, and pulls it back. This validates the build/push/pull mechanics without AWS credentials.

LocalStack's ECR API requires LocalStack ECR support. If you have a LocalStack auth token, test that mode with:

```bash
export LOCALSTACK_AUTH_TOKEN="<localstack-token>"
make localstack-ecr-api-smoke
```

Stop LocalStack and the local registry when finished:

```bash
make localstack-down
```

### Local Kubernetes Application Test

For Minikube validation, load the locally built image into Minikube and install the application chart without the AWS ALB ingress:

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

kubectl port-forward -n platform-dev svc/platform-app 18081:80
```

Then open:

```text
http://127.0.0.1:18081
```

Use `Ctrl+C` to stop only the port-forward. The Kubernetes deployment keeps running.

---

## 🚀 DEPLOYMENT PHASES

### PHASE 1: Foundation Setup (30 minutes)

#### Step 1.1: Create Monitoring Namespace with PSS

```bash
kubectl apply -f monitoring/rbac/00-rbac-prometheus.yaml
kubectl apply -f monitoring/secrets/grafana-admin-secret.yaml
```

Verify:
```bash
kubectl get namespace monitoring -o yaml | grep pod-security
kubectl get secret grafana-admin-credentials -n monitoring
kubectl get resourcequota -n monitoring
kubectl get networkpolicy -n monitoring
```

#### Step 1.2: Helm Repository Setup

```bash
# Add Prometheus Community Helm repo
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update

# Verify
helm repo list | grep -E "prometheus|grafana"
```

---

### PHASE 2: Prometheus Stack Deployment (45 minutes)

#### Step 2.1: Deploy kube-prometheus-stack

```bash
# Local Minikube/workstation validation. Uses standard storage class and reduced resources.
helm upgrade --install kube-prometheus-stack \
  prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace \
  --values monitoring/prometheus/kube-prometheus-stack-values.yaml \
  --values monitoring/prometheus/values-local.yaml \
  --timeout ${HELM_TIMEOUT} \
  --wait

# EKS environment deployment. Replace ${ENVIRONMENT} with dev, staging, or prod.
helm upgrade --install kube-prometheus-stack \
  prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace \
  --values monitoring/prometheus/kube-prometheus-stack-values.yaml \
  --values monitoring/prometheus/values-${ENVIRONMENT}.yaml \
  --timeout ${HELM_TIMEOUT} \
  --wait

# If a previous install was interrupted with Ctrl+C, the release may show
# STATUS: failed. Re-run the same helm upgrade --install command and let it
# finish; do not interrupt while --wait is still waiting for pods and PVCs.
```

Use `values-local.yaml` when `kubectl config current-context` is `minikube`. The base values use AWS EKS storage classes such as `gp3`, which are not available in Minikube.
The local values also disable node-exporter because Minikube Pod Security baseline blocks its required host namespaces, host ports, and hostPath mounts. Keep node-exporter enabled in EKS environments.

```bash
kubectl get storageclass
helm status kube-prometheus-stack -n monitoring
```

If you previously applied older namespace labels and still see restricted-mode warnings for node-exporter, remove the warning label. Node-exporter legitimately uses host mounts to collect node metrics.

```bash
kubectl label namespace monitoring pod-security.kubernetes.io/warn- --overwrite || true
```

```bash
# Verify deployment
kubectl rollout status statefulset/prometheus-kube-prometheus-stack-prometheus -n monitoring --timeout=5m
kubectl rollout status deployment/kube-prometheus-stack-grafana -n monitoring --timeout=5m
kubectl rollout status statefulset/alertmanager-kube-prometheus-stack-alertmanager -n monitoring --timeout=5m
```

#### Step 2.2: Verify Prometheus Scraping

```bash
# Port forward to Prometheus
kubectl port-forward -n monitoring svc/kube-prometheus-stack-prometheus 9090:9090 &

# Check targets
curl -s http://localhost:9090/api/v1/targets | jq '.data.activeTargets | length'

# Expected: See metrics from:
# - kubernetes-apiservers
# - kubernetes-nodes
# - kubernetes-cadvisor
# - platform-app (if deployed)
```

#### Step 2.3: Deploy Alert Rules

```bash
kubectl apply -f monitoring/prometheus/rules-platform-app.yaml

# Verify PrometheusRules are recognized
kubectl get prometheusrules -n monitoring
kubectl describe prometheusrule platform-app-rules -n monitoring
```

---

### PHASE 3: Logging Stack Deployment (40 minutes)

#### Step 3.1: Deploy Loki Stack with Promtail

```bash
# Using the enhanced Loki values with retention policy
helm upgrade --install loki-stack \
  grafana/loki-stack \
  --namespace monitoring \
  --values monitoring/loki/loki-stack-values.yaml \
  --timeout ${HELM_TIMEOUT} \
  --wait

# Verify deployment
kubectl rollout status statefulset/loki-stack -n monitoring --timeout=5m
kubectl rollout status daemonset/loki-stack-promtail -n monitoring --timeout=5m
```

#### Step 3.2: Verify Log Shipping

```bash
# Check Promtail DaemonSet
kubectl get daemonset -n monitoring
kubectl get pods -n monitoring -l app.kubernetes.io/name=promtail

# Verify logs are being shipped to Loki
kubectl logs -n monitoring -l app.kubernetes.io/name=promtail --tail=20

# Check Loki is receiving logs
kubectl port-forward -n monitoring svc/loki 3100:3100 &
curl -s http://localhost:3100/loki/api/v1/query_range?query=\{job=%22kubernetes-pods%22\} | jq '.data.result | length'
```

#### Step 3.3: Configure Log Retention

```bash
# Verify retention policy is set
kubectl get configmap -n monitoring loki-config -o yaml | grep retention_period

# Should show: retention_period: 720h (30 days)
```

---

### PHASE 4: Observability Stack Monitoring (30 minutes)

#### Step 4.1: Deploy Monitoring-of-Monitoring Resources

```bash
kubectl apply -f monitoring/observability/01-observability-stack-monitoring.yaml

# Verify ServiceMonitors
kubectl get servicemonitor -n monitoring
kubectl get servicemonitor -n monitoring -o json | jq '.items[].metadata.name'

# Should include:
# - prometheus-self
# - alertmanager
# - loki
# - promtail
# - grafana
```

#### Step 4.2: Verify Self-Monitoring

```bash
# Check that observability stack metrics appear in Prometheus
kubectl port-forward -n monitoring svc/kube-prometheus-stack-prometheus 9090:9090 &

# Query observability metrics
curl -s 'http://localhost:9090/api/v1/query?query=up%7Bjob%3D%22prometheus-self%22%7D' | jq '.data.result'

# Should return: [{"metric":{"job":"prometheus-self",...},"value":["timestamp","1"]}]
```

---

### PHASE 5: Configure Alertmanager (25 minutes)

#### Step 5.1: Configure Alert Routing

Edit the Alertmanager configuration in kube-prometheus-stack-values.yaml:

```yaml
# monitoring/prometheus/kube-prometheus-stack-values.yaml
alertmanager:
  config:
    global:
      resolve_timeout: 5m
      # Add Slack webhook URL
      # slack_api_url: ${SLACK_WEBHOOK_URL}
    
    route:
      receiver: default
      group_by: ["alertname", "cluster", "service", "severity"]
      routes:
        # Critical alerts
        - receiver: "critical"
          matchers:
            - severity: "critical"
    
    receivers:
      - name: "default"
        slack_configs:
          - api_url: "${SLACK_WEBHOOK_URL}"
            channel: "#alerts"
```

#### Step 5.2: Update Helm Release

```bash
helm upgrade kube-prometheus-stack \
  prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --values monitoring/prometheus/kube-prometheus-stack-values.yaml \
  --reuse-values \
  --wait

# Verify Alertmanager configuration
kubectl get secret -n monitoring alertmanager-kube-prometheus-stack -o yaml | grep -A 100 'data:' | grep alertmanager.yaml | head -1
```

#### Step 5.3: Test Alert Routing

```bash
# Port forward to Alertmanager
kubectl port-forward -n monitoring svc/alertmanager-operated 9093:9093 &

# Check routing configuration
curl -s http://localhost:9093/api/v1/alerts | jq '.data | length'
```

---

### PHASE 6: GitOps Integration (20 minutes)

#### Step 6.1: Create Monitoring Argo CD Application

```bash
kubectl apply -f gitops/argocd/monitoring-dev.yaml
kubectl apply -f gitops/argocd/monitoring-staging.yaml
kubectl apply -f gitops/argocd/monitoring-prod.yaml
```

#### Step 6.2: Sync ArgoCD Application

```bash
# Check application status
kubectl get application -n argocd monitoring-stack-prod

# Manually sync if needed
argocd app sync monitoring-stack-prod --force

# Wait for sync
argocd app wait monitoring-stack-prod --health --sync --timeout 300
```

---

### PHASE 7: Grafana Dashboard Configuration (20 minutes)

#### Step 7.1: Access Grafana

```bash
# Get Grafana admin credentials
kubectl get secret -n monitoring grafana-admin-credentials -o jsonpath='{.data.admin-user}' | base64 -d
kubectl get secret -n monitoring grafana-admin-credentials -o jsonpath='{.data.admin-password}' | base64 -d

# Port forward to Grafana
kubectl port-forward -n monitoring svc/kube-prometheus-stack-grafana 3000:80 &

# Open browser to http://localhost:3000
```

#### Step 7.2: Verify Datasources

```bash
# Prometheus datasource should auto-discover
# Loki datasource should auto-discover
# Check both are configured and healthy
```

#### Step 7.3: Import Dashboards

```bash
# Import dashboard JSON manually, or wrap it in a ConfigMap labeled grafana_dashboard=1.
# The JSON example lives at monitoring/grafana/platform-app-dashboard.json.

# Auto-discover dashboards labeled with grafana_dashboard=1
kubectl get configmap -n monitoring -l grafana_dashboard=1
```

---

### PHASE 8: Validation & Testing (30 minutes)

#### Step 8.1: Run Validation Tests

```bash
# 1. Verify all pods are running
kubectl get pods -n monitoring
# All should show 1/1 Ready, Running

# 2. Check PVC claims are bound
kubectl get pvc -n monitoring
# All should show Bound

# 3. Verify no pod errors
kubectl get events -n monitoring --sort-by='.lastTimestamp' | grep -i error

# 4. Check resource quotas
kubectl describe resourcequota monitoring-quota -n monitoring

# 5. Check NetworkPolicies
kubectl get networkpolicy -n monitoring
```

#### Step 8.2: Test Alert Firing

```bash
# Trigger a test alert in a non-production namespace only.
kubectl scale deployment platform-app --replicas=0 -n platform-dev

# Wait 2-3 minutes and check Prometheus
# Alert: PlatformAppEndpointDown should fire

# Scale back up
kubectl scale deployment platform-app --replicas=2 -n platform-dev
```

#### Step 8.3: Verify Logging

```bash
# Generate some logs
kubectl exec -n platform-prod deployment/platform-app -- \
  curl http://localhost:8080/actuator/health

# Query logs in Grafana Explore or via Loki API
kubectl port-forward -n monitoring svc/loki 3100:3100 &

# Query recent logs
curl -s 'http://localhost:3100/loki/api/v1/query_range?query=%7Bnamespace%3D%22platform-prod%22%7D&limit=10' | \
  jq '.data.result[] | {namespace: .stream.namespace, pod: .stream.pod, values: (.values | length)}'
```

#### Step 8.4: Verify Monitoring-of-Monitoring

```bash
# Check that observability components are being monitored
kubectl port-forward -n monitoring svc/kube-prometheus-stack-prometheus 9090:9090 &

# Query observability metrics
echo "Prometheus health:"
curl -s 'http://localhost:9090/api/v1/query?query=up%7Bjob%3D%22prometheus-self%22%7D' | jq '.data.result[0].value[1]'

echo "Alertmanager health:"
curl -s 'http://localhost:9090/api/v1/query?query=up%7Bjob%3D%22alertmanager%22%7D' | jq '.data.result[0].value[1]'

echo "Loki health:"
curl -s 'http://localhost:9090/api/v1/query?query=up%7Bjob%3D%22loki%22%7D' | jq '.data.result[0].value[1]'
```

---

## 🔄 POST-DEPLOYMENT CHECKLIST

### Immediate Actions (After Deployment)

- [ ] All monitoring pods are running and ready
- [ ] Prometheus is scraping metrics from all configured jobs
- [ ] Promtail/Fluent Bit DaemonSets are running on all nodes
- [ ] Loki is receiving and storing logs
- [ ] Grafana dashboards are accessible
- [ ] Alertmanager is configured with notification channels
- [ ] Test alert firing and notification delivery

### Configuration Actions (Week 1)

- [ ] Configure Slack/PagerDuty/email alerts
- [ ] Import production dashboards from monitoring stack
- [ ] Calibrate alert thresholds for your environment
- [ ] Configure log retention policies per application
- [ ] Set up backup strategy for Prometheus and Grafana
- [ ] Implement log sampling for high-volume applications

### Operational Actions (Week 2)

- [ ] Create runbooks for common alerts
- [ ] Set up on-call rotation and notification routing
- [ ] Train team on monitoring stack operation
- [ ] Document custom metrics and dashboards
- [ ] Implement log rotation and cleanup policies
- [ ] Set up monitoring for monitoring (verify it's working)

---

## 🔧 TROUBLESHOOTING GUIDE

### Issue: Prometheus Not Scraping Targets

**Symptoms**: Targets showing as "Down" in Prometheus UI

**Diagnosis**:
```bash
kubectl logs -n monitoring -l app.kubernetes.io/name=prometheus --tail=50 | grep -i error

# Check service discovery
kubectl get endpoints -A | grep monitoring
```

**Resolution**:
- Verify ServiceMonitor labels match selector in PrometheusRule
- Check pod annotations (prometheus.io/scrape, prometheus.io/port)
- Verify RBAC permissions (see RBAC audit section)
- Check NetworkPolicies aren't blocking scraping

### Issue: Promtail Not Collecting Logs

**Symptoms**: No logs appearing in Loki, Promtail pods showing errors

**Diagnosis**:
```bash
kubectl logs -n monitoring -l app.kubernetes.io/name=promtail --tail=50

# Check Loki connectivity
kubectl exec -n monitoring -it pod/loki-* -- curl http://localhost:3100/ready
```

**Resolution**:
- Verify Promtail configuration has correct Loki URL
- Check pod has volumeMounts for /var/log/containers
- Verify Kubernetes metadata enrichment rules in Promtail config
- Increase Promtail resource limits if pods are being evicted

### Issue: Alerts Not Firing

**Symptoms**: Expected alerts not appearing in Alertmanager

**Diagnosis**:
```bash
# Check PrometheusRules were loaded
kubectl get prometheusrules -n monitoring
kubectl describe prometheusrule platform-app-rules -n monitoring

# Test PromQL expressions manually
kubectl port-forward -n monitoring svc/kube-prometheus-stack-prometheus 9090:9090 &
# Test query in http://localhost:9090/graph
```

**Resolution**:
- Verify PromQL syntax using `./scripts/check-prometheus-rules.py`
- Check metrics exist using expression in Prometheus UI
- Verify for/labels/annotations are correctly formatted
- Check alert thresholds are appropriate for your environment

### Issue: High Memory Usage

**Symptoms**: Prometheus or Loki pods being OOMKilled

**Diagnosis**:
```bash
kubectl top pod -n monitoring
kubectl describe node | grep -A 5 "Allocated resources"
```

**Resolution**:
- Increase resource limits in values files
- Reduce Prometheus retention period
- Implement metric relabeling to drop high-cardinality metrics
- Add metric sampling for high-volume sources

---

## 📊 MONITORING CHECKLIST

### Daily Monitoring Tasks

```bash
# 1. Check all monitoring pods are healthy
kubectl get pods -n monitoring

# 2. Verify no PVC are full
kubectl get pvc -n monitoring
for pvc in $(kubectl get pvc -n monitoring -o name); do
  used=$(kubectl exec -n monitoring $(kubectl get pod -n monitoring -o name | head -1) -- \
    df /mnt | awk 'NR==2 {print $5}')
  echo "$pvc usage: $used"
done

# 3. Check for failed alerts
kubectl port-forward -n monitoring svc/kube-prometheus-stack-prometheus 9090:9090 &
curl -s http://localhost:9090/api/v1/alerts | jq '.data[] | select(.state=="firing") | .labels.alertname'

# 4. Verify log ingestion rate
curl -s 'http://localhost:3100/loki/api/v1/query?query=rate(loki_ingester_chunks_created_total[5m])' | jq
```

### Weekly Monitoring Tasks

- [ ] Review alert thresholds and adjust as needed
- [ ] Check storage usage trends (is it growing linearly?)
- [ ] Review any missed or flapping alerts
- [ ] Verify backup/snapshot schedules are running
- [ ] Rotate credentials (Grafana admin, auth tokens)

### Monthly Monitoring Tasks

- [ ] Review and optimize dashboards
- [ ] Audit log retention and storage
- [ ] Analyze cost trends
- [ ] Plan capacity for next quarter
- [ ] Review and update runbooks

---

## 🔐 SECURITY HARDENING

### Implemented Security Controls

✅ **RBAC**: Least-privilege ClusterRoles per component  
✅ **PSS**: Pod Security Standards (restricted) enforced  
✅ **NetworkPolicies**: Restrict ingress/egress traffic  
✅ **SecurityContext**: Non-root, read-only filesystem  
✅ **Resource Quotas**: Prevent resource exhaustion  
✅ **Secret Rotation**: External Secrets integration ready  
✅ **Audit Logging**: Kubernetes audit logs tracked  

### Recommended Additional Controls

- [ ] Implement Grafana OAuth2/OIDC integration
- [ ] Enable Prometheus authentication (reverse proxy)
- [ ] Use ExternalSecrets for credential management
- [ ] Implement TLS for inter-component communication
- [ ] Set up audit logging for configuration changes
- [ ] Implement image scanning in CI/CD
- [ ] Use private Helm repositories

---

## 📈 COST OPTIMIZATION

### Current Estimated Costs (AWS EKS)

| Component | Compute | Storage | Monthly Cost |
|-----------|---------|---------|--------------|
| Prometheus | 2-4 CPU, 4GB RAM | 50Gi EBS (gp3) | ~$80 |
| Loki | 1-2 CPU, 512MB RAM | 50Gi EBS (gp3) | ~$70 |
| Grafana | 0.5 CPU, 512MB RAM | 10Gi EBS (gp3) | ~$30 |
| **Total** | | | **~$180** |

### Cost Reduction Strategies

1. **Use S3 for Loki storage**: Move from EBS to S3 (~$0.023/GB/month)
2. **Compress metrics**: Use `compression: snappy` in Prometheus
3. **Implement retention**: 30-day retention reduces storage
4. **Sample logs**: Drop debug logs in production
5. **Use Reserved Instances**: Lock in compute for 1-3 years
6. **Reserved Storage**: Buy EBS capacity reservations

---

## 🚪 NEXT STEPS

### Immediate (This Week)

1. [ ] Complete all Phase 1-8 deployment steps
2. [ ] Run validation tests
3. [ ] Train team on monitoring stack
4. [ ] Configure alerting channels (Slack, email, PagerDuty)

### Short-term (This Month)

1. [ ] Implement distributed tracing (Jaeger/Tempo)
2. [ ] Add custom business metrics from applications
3. [ ] Create SLO/SLI dashboards
4. [ ] Implement backup strategy
5. [ ] Complete runbook documentation

### Medium-term (This Quarter)

1. [ ] Evaluate ELK alternative to Loki
2. [ ] Implement OpenTelemetry instrumentation
3. [ ] Add cost optimization monitoring
4. [ ] Plan multi-region monitoring
5. [ ] Implement auto-remediation workflows

---

## 📚 REFERENCES & DOCUMENTATION

### Official Documentation

- [kube-prometheus-stack](https://prometheus-community.github.io/helm-charts)
- [Prometheus Operator](https://prometheus-operator.dev/)
- [Loki](https://grafana.com/docs/loki/latest/)
- [Promtail](https://grafana.com/docs/loki/latest/clients/promtail/)
- [Kubernetes RBAC](https://kubernetes.io/docs/reference/access-authn-authz/rbac/)
- [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/)

### Helpful Commands

```bash
# View all monitoring components
kubectl get all -n monitoring

# Get Prometheus query examples
kubectl port-forward -n monitoring svc/kube-prometheus-stack-prometheus 9090:9090

# Get Grafana access
kubectl port-forward -n monitoring svc/kube-prometheus-stack-grafana 3000:80

# View logs
kubectl logs -f -n monitoring -l app.kubernetes.io/name=prometheus

# Describe issues
kubectl describe pod <pod-name> -n monitoring
kubectl events pod <pod-name> -n monitoring
```

---

**Report Generated**: May 21, 2026  
**Next Review**: After 2 weeks of production operation  
**Estimated Completion Time**: 4-6 hours for full deployment  
**Support**: Contact: platform-team@example.com
