# CI/CD, security and promotion runbook

This is the source-defined delivery workflow and configuration guide. Protected release runtime and Jenkins runtime remain unverified. For the active rules, release gates and evidence boundaries, read [CI/CD flow](ci-cd-flow.md), [release readiness](phase10-release-readiness.md), and [security notes](security.md). Commands run from the repository root.

## CI/CD

### Pipeline Flow

1. Developer pushes code to Git.
2. Jenkins or GitLab CI checks out the repository.
3. Maven static checks, tests, and package stages run.
4. SonarQube quality gate runs when configured.
5. Trivy scans the repository filesystem.
6. Helm lint and template validation run.
7. On the protected GitLab release path, Docker builds an immutable image tag.
8. Trivy scans the image.
9. CI publishes the scanned image to ECR only with AWS credentials and manual approval.
10. On the GitLab path, CI proposes a Draft Merge Request with GitOps values for the selected environment.
11. After review and merge of the proposed changes, the intended Argo CD behavior is to reconcile the cluster from Git.

### GitLab CI

The root `.gitlab-ci.yml` includes `ci/gitlab-ci.yml`.

Configure these variables for real AWS/ECR promotion:

```text
AWS_ACCOUNT_ID
AWS_ACCESS_KEY_ID
AWS_SECRET_ACCESS_KEY
AWS_REGION
ECR_REPOSITORY
SONAR_HOST_URL
SONAR_TOKEN
GITLAB_TOKEN
```

Normal branch, MR and `main` validation can pass without AWS variables. The protected-tag release path requires its AWS credentials and fails closed when required credentials are missing. This keeps the project useful as a portfolio repo before cloud credentials are configured.

Useful GitLab jobs:

- `monitoring-rules-validate`: validates PrometheusRule CRD syntax through the project helper.
- `docker-build`, `trivy-image`, and `docker-push`: build, scan, and then push the image only on a protected `release-vX.Y.Z` tag; `docker-push` is manual and requires the AWS variables above.
- `localstack-image-pipeline`: manual AWS-free image build/push/pull test.
- `helm-validate`: validates the app chart.
- `monitoring-helm-validate`: renders Prometheus and Loki chart values.
- `gitops-update`: manual job on a protected release tag that proposes a Draft GitOps promotion merge request; it does not update `main` directly.

### GitHub Actions

`.github/workflows/ci.yml` mirrors the validation jobs for the GitHub copy of this repository: Maven Checkstyle and unit tests, Terraform validation for all four roots, Helm lint/template, Prometheus rule validation with the observability unit tests, and the Trivy filesystem scan using the same pinned image as GitLab CI. Release-only jobs (ECR push, GitOps promotion, SonarQube Quality Gate) are not reproduced there.

### Jenkins

Create these Jenkins credentials or replace the IDs in `ci/Jenkinsfile`:

- `aws-jenkins-credentials`: AWS access key with ECR push and optional Terraform permissions.
- `gitops-repo-token`: username/password or token that can push to the GitOps repository.
- `sonarqube`: SonarQube server configuration in Jenkins global settings.

Required Jenkins tools/plugins:

- JDK 17 named `jdk17`
- Maven named `maven3`
- Docker Pipeline
- SonarQube Scanner
- Pipeline AWS Steps or AWS Credentials Binding
- Credentials Binding

Run with `TARGET_ENV=dev` first. Use manual promotion for `staging` and `prod`.

## Security and DevSecOps

### Scanning

Filesystem scan:

```bash
trivy fs --config security/trivy/trivy.yaml .
```

Image scan:

```bash
trivy image --severity HIGH,CRITICAL --ignore-unfixed \
  123456789012.dkr.ecr.us-east-1.amazonaws.com/platform-app:dev-1-a1b2c3d4
```

Terraform and Kubernetes IaC scan:

```bash
checkov --config-file security/checkov/checkov.yaml
```

SonarQube properties are in `security/sonarqube/sonar-project.properties`. Jenkins and GitLab can run Maven Sonar analysis when Sonar variables are configured.

### Secret Management

Use runtime-only secrets. Review the [security notes](security.md) for the historical Grafana credential finding before publication. For production, replace placeholder Helm Secret templates with one of:

- AWS Secrets Manager plus External Secrets Operator
- Sealed Secrets
- Argo CD Vault Plugin
- EKS Pod Identity or IRSA for app-to-AWS access

Store CI secrets in Jenkins credentials or GitLab protected variables.

### Image Tagging

CI uses immutable tags:

```text
<environment>-<build-number>-<git-short-sha>
```

Examples:

- `dev-42-a1b2c3d4`
- `staging-43-a1b2c3d4`
- `prod-44-a1b2c3d4`

ECR lifecycle rules remove untagged images and retain release-style tags.

## Environment Promotion

- `dev`: intended low-friction promotion; the current GitLab definition requires protected-tag release gates and a manually approved Draft MR.
- `staging`: manual approval, then a GitOps values proposal.
- `prod`: manual approval, GitOps values proposal and review, then intended Argo CD reconciliation.

Promotion is a reviewed Git commit to `gitops/environments/<env>/app-values.yaml`, giving audit history and rollback through `git revert`. Do not write directly to protected `main`.
