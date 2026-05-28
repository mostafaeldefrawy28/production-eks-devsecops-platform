# CI/CD Flow

The pipeline is designed to build trust before promotion:

1. Checkout.
2. Maven static checks.
3. Unit tests.
4. Maven package.
5. SonarQube analysis.
6. SonarQube quality gate.
7. Trivy filesystem scan.
8. Docker build.
9. Trivy image scan.
10. Push immutable image to ECR.
11. Helm lint and template validation.
12. Update GitOps values after approval where required.
13. Notify from the post-build placeholder.

## Promotion

`dev` can be automated. `staging` and `prod` use manual approvals in Jenkins and manual GitLab jobs. The promotion artifact is a Git commit that changes the image tag in:

```text
gitops/environments/<env>/app-values.yaml
```

This keeps production delivery auditable and reversible.

## Required Jenkins Credentials

- `aws-jenkins-credentials`
- `gitops-repo-token`
- SonarQube server named `sonarqube`

