# Current Platform State

> Current portfolio scope: [locally validated platform, AWS intentionally deferred](portfolio-assessment.md).
> Historical claims and commit snapshots below retain their original dates.

> Historical baseline. The 2026-11-02 upgrade changes current application/CI/infra sources. Use [current runtime validation](container-validation.md) and [upgrade report](production-upgrade-report.md) for new claims; evidence below retains its original scope.

This document freezes the AWS EKS implementation before the on-prem HA platform is added. The existing EKS path remains the reference managed-Kubernetes implementation and must stay runnable.

## Implemented

- Terraform modules and environment entry points for VPC, EKS, managed node groups, ECR, IAM, and OIDC/IRSA.
- Spring Boot application with health, readiness, liveness, status, and Prometheus endpoints.
- Docker packaging with a non-root runtime user.
- Jenkins and GitLab CI definitions for Maven, SonarQube, Trivy, Checkov, Docker, Helm, ECR, and GitOps promotion.
- Helm chart with namespaces, probes, resources, HPA, PDB, RBAC, hardened security contexts, ingress, Secret/ConfigMap templates, and ServiceMonitor support.
- Argo CD applications and environment values for dev, staging, and prod, plus a local Minikube application.
- kube-prometheus-stack values, Prometheus rules, ServiceMonitors, Loki/Promtail values, and a Grafana application dashboard.
- Dashboard provisioning through the Grafana sidecar and `monitoring/grafana/kustomization.yaml`.
- LocalStack/local-registry smoke-test automation.

## Locally Validated

The baseline run on 2026-08-07 passed every check available in this workstation:

- Terraform format, initialization, and validation for dev, staging, and prod.
- Helm lint and rendering for the application chart in all three environments.
- Helm rendering for kube-prometheus-stack and Loki/Promtail in all three environments.
- PrometheusRule extraction and syntax validation.

The exact command, versions, and skipped checks are recorded in [baseline-validation.md](baseline-validation.md).

## AWS-Dependent

These artifacts exist but require an AWS account, credentials, permissions, networking, and potentially billable resources before they can be called runtime-validated:

- Terraform plan/apply/destroy against real AWS state.
- EKS control-plane and managed-node-group health.
- ECR authentication, push, pull, and lifecycle behavior.
- OIDC/IRSA behavior for the AWS Load Balancer Controller.
- ALB provisioning, ACM certificate attachment, DNS, and external HTTPS.
- EBS-backed `gp3` persistence and multi-AZ workload behavior.
- Jenkins/GitLab promotion using real AWS and Git credentials.

## Placeholders and Future Hardening

The following values are examples, not deployment-ready secrets or identities:

- Account IDs, repository URLs, hostnames, email addresses, Slack channels, and PagerDuty team names.
- `replace-with-*` application and Grafana credentials.
- ACM certificate ARNs, TLS Secret names, and example DNS names.
- Commented Alertmanager Slack/PagerDuty receivers.
- Remote-state backend files copied from `backend.tf.example`.

Before a real deployment:

1. keep credentials in Jenkins/GitLab protected stores or a secrets manager;
2. replace the chart-created placeholder Secret with External Secrets, Sealed Secrets, or an equivalent controller;
3. provision and verify DNS, ACM certificates, and ingress annotations;
4. configure Alertmanager receivers through protected Secret material;
5. review IAM and RBAC against the deployed controller versions;
6. run AWS plans and applies only after cost and permission review.

The existing EKS logging path remains Loki + Promtail for compatibility. It is not removed during this freeze. All new on-prem logging work must use Grafana Alloy; see [promtail-to-alloy.md](promtail-to-alloy.md).

## Reusable Assets for the On-Prem Platform

- The application source and Dockerfile.
- The Helm chart, with separate on-prem values for ingress, registry, storage, and platform-specific settings.
- The GitOps promotion model in which CI updates Git and Argo CD deploys.
- The ServiceMonitor, PrometheusRule, and Grafana dashboard concepts.
- The strict separation between portable checks and infrastructure-dependent validation.

AWS-specific Terraform, ECR, ALB, ACM, IRSA, and `gp3` settings are not portable and must not be reused unchanged.

## Phase 0 Success Criteria

- The existing validation script still passes as far as installed dependencies allow.
- The application dashboard renders as a labeled ConfigMap and can be discovered by the Grafana sidecar.
- Placeholder Secret/TLS configuration is explicitly identified.
- The Promtail-to-Alloy direction is documented without removing Promtail.
- No existing AWS/EKS implementation file is redesigned.

## Rollback

Phase 0 is documentation and dashboard provisioning only. To roll it back, remove the Phase 0 documentation and dashboard Kustomization source, then remove the `monitoring/grafana` source from the three monitoring Argo CD Applications. Do not revert unrelated README or screenshot changes.

## Evidence to Capture

- A successful `./scripts/validate.sh` summary.
- The rendered `platform-app-grafana-dashboard` ConfigMap.
- Grafana showing the automatically provisioned “Production EKS Platform App” dashboard.
