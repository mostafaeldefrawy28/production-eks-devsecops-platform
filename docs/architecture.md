# Architecture

This project combines three patterns into one platform repository:

- Project 30: production-like Jenkins pipeline with SonarQube, Trivy, EKS, Prometheus, Grafana, and Terraform.
- Project 18: Java Maven application delivery with Docker, Jenkins, Helm, Kubernetes, and Argo CD.
- Project 36: EKS infrastructure and Kubernetes production patterns such as OIDC, ALB ingress, TLS, RBAC, ConfigMaps, Secrets, HPA, and monitoring.

## Target State

Terraform provisions AWS networking, ECR, IAM/OIDC, and EKS. CI builds and secures the application image, pushes it to ECR, and updates GitOps values. Argo CD deploys the Helm chart into environment-specific namespaces.

## Components

- `app`: Spring Boot service with health and Prometheus endpoints.
- `terraform`: infrastructure modules and environment entrypoints.
- `helm/platform-app`: Kubernetes packaging and production controls.
- `gitops`: Argo CD applications and environment values.
- `ci`: Jenkins and GitLab CI pipelines.
- `monitoring`: Prometheus rules, Grafana dashboard, Alertmanager and Loki values.
- `security`: Trivy, SonarQube, and Checkov configuration.

## AWS Notes

The Terraform configuration creates public and private subnets suitable for ALB plus private worker nodes. The EKS module enables OIDC, which is used by the IAM module to create an IRSA role for the AWS Load Balancer Controller. Remote state is represented through `backend.tf.example` files to avoid committing account-specific state settings.

