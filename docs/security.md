# Security

This project includes DevSecOps controls across code, dependencies, containers, infrastructure, and Kubernetes delivery.

## CI Security Gates

- SonarQube static analysis and quality gate.
- Trivy filesystem scan.
- Trivy image scan before ECR promotion.
- Checkov scan for Terraform, Helm, and Kubernetes manifests.

## Secrets

No real secrets are stored in Git. The Helm chart includes only placeholder secret values. Replace the template with one of:

- External Secrets Operator with AWS Secrets Manager.
- Sealed Secrets.
- Argo CD Vault Plugin.

## IAM and RBAC

Terraform creates OIDC-backed IRSA for the AWS Load Balancer Controller. Kubernetes RBAC is scoped to the app namespace. For a real production implementation, review every IAM action against the controller and application requirements, then reduce permissions to the smallest working set.

## Container Hardening

The app image runs as a non-root user. The Helm chart disables privilege escalation, drops Linux capabilities, uses a runtime default seccomp profile, and mounts `/tmp` as an emptyDir to support a read-only root filesystem.

