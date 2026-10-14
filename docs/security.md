# Security

This project includes DevSecOps controls across code, dependencies, containers, infrastructure, and Kubernetes delivery.

## CI Security Gates

- SonarQube static analysis and quality gate.
- Trivy filesystem scan.
- Trivy image scan before ECR promotion.
- Checkov scan for Terraform, Helm, and Kubernetes manifests.

## Secrets

No real secrets are stored in Git. The following committed values are explicit placeholders and must not be used as credentials:

- `replace-with-strong-password-before-deploy` in the Grafana example Secret.
- `replace-with-external-secrets-or-sealed-secrets` in application values.
- Example GitLab/Jenkins tokens, repository credentials, webhook URLs, and receiver names.

Replace the chart-created Secret with one of:

- External Secrets Operator with AWS Secrets Manager.
- Sealed Secrets.
- Argo CD Vault Plugin.

TLS hostnames, ACM account IDs/certificate ARNs, and Kubernetes TLS Secret names are also examples. A real deployment must provision DNS and certificate material first, then override every `example.com`, `123456789012`, and `replace-me` value.

## IAM and RBAC

Terraform creates OIDC-backed IRSA for the AWS Load Balancer Controller. Kubernetes RBAC is scoped to the app namespace. For a real production implementation, review every IAM action against the controller and application requirements, then reduce permissions to the smallest working set.

## Container Hardening

The app image runs as a non-root user. The Helm chart disables privilege escalation, drops Linux capabilities, uses a runtime default seccomp profile, and mounts `/tmp` as an emptyDir to support a read-only root filesystem.
