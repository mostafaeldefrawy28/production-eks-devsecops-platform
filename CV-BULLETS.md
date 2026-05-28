# Production EKS DevSecOps Platform with GitOps and Observability

## Resume Bullets

- Built a production-style DevSecOps platform on AWS EKS using Terraform, Helm, Argo CD, Jenkins/GitLab CI, and Amazon ECR to automate infrastructure provisioning, container delivery, and GitOps-based deployments.
- Designed CI/CD pipelines for a Spring Boot application with Maven tests, SonarQube quality gates, Trivy filesystem/image scans, Docker image build and push, Helm validation, and controlled promotion across dev, staging, and prod.
- Implemented Kubernetes production controls including namespace separation, readiness/liveness probes, HPA, resource requests/limits, PodDisruptionBudgets, RBAC, Secrets, ConfigMaps, TLS ingress, and rolling updates.
- Integrated observability with Prometheus, Grafana, Alertmanager, ServiceMonitor resources, custom alert rules, and optional Loki/Promtail logging for pod health, HTTP errors, resource saturation, replica mismatch, and endpoint availability.
- Structured the platform as a portfolio-ready DevOps repository with reusable Terraform modules, environment-specific configuration, GitOps manifests, validation scripts, security scanning examples, and operational documentation.

## Short Version

- Delivered an end-to-end AWS EKS DevSecOps platform using Terraform, Helm, Argo CD, Jenkins/GitLab CI, ECR, SonarQube, Trivy, Prometheus, Grafana, and Alertmanager.
- Automated secure container delivery for a Spring Boot service with CI quality gates, vulnerability scanning, immutable image tagging, Helm validation, and GitOps-driven environment promotion.
- Hardened Kubernetes workloads with probes, autoscaling, resource limits, RBAC, PDBs, TLS ingress, Secrets/ConfigMaps, and namespace isolation for dev, staging, and prod.

## Interview Pitch

Built a complete EKS DevSecOps platform that provisions AWS infrastructure with Terraform, builds and scans a Spring Boot container through CI/CD, promotes releases through GitOps with Argo CD, and monitors production signals with Prometheus, Grafana, Alertmanager, and optional Loki logging.
