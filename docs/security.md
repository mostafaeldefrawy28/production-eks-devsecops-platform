# Security

This project includes DevSecOps controls across code, dependencies, containers, infrastructure, and Kubernetes delivery.

## CI Security Gates

- SonarQube static analysis and quality gate.
- Trivy filesystem scan.
- Trivy image scan before ECR promotion.
- Terraform validation and Helm/monitoring checks in the GitLab definition; Checkov is not an enforced job in the current GitLab pipeline.

## Secrets

Do **not** assume the repository history is secret-free. An old Grafana administrator credential was reported in public Git history; its use or reuse has not been established. Treat it as exposed, investigate affected environments and rotate/invalidate it where applicable before actively sharing the repository. A read-only secret scan of the proposed public tree and history is still pending; do not publish credential values or raw scanner findings. Current configuration refers to an existing Kubernetes Secret rather than committing the Grafana password manifest.

Other example values are placeholders and must not be used as credentials:

- `replace-with-external-secrets-or-sealed-secrets` in application values.
- Example GitLab/Jenkins tokens, repository credentials, webhook URLs, and receiver names.

For a real deployment, supply the referenced Secret through an approved mechanism such as:

- External Secrets Operator with AWS Secrets Manager.
- Sealed Secrets.
- Argo CD Vault Plugin.

TLS hostnames, ACM account IDs/certificate ARNs, and Kubernetes TLS Secret names are also examples. A real deployment must provision DNS and certificate material first, then override every `example.com`, `123456789012`, and `replace-me` value.

## IAM and RBAC

Terraform creates OIDC-backed IRSA for the AWS Load Balancer Controller. Kubernetes RBAC is scoped to the app namespace. For a real production implementation, review every IAM action against the controller and application requirements, then reduce permissions to the smallest working set.

## Container Hardening

The app image runs as a non-root user. The Helm chart disables privilege escalation, drops Linux capabilities, uses a runtime default seccomp profile, and mounts `/tmp` as an emptyDir to support a read-only root filesystem.
