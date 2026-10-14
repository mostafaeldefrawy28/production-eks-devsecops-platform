# CI/CD Flow

This is a **source-defined workflow**, not proof that a protected release has run. The active GitLab definitions are [`.gitlab-ci.yml`](../.gitlab-ci.yml) and [`ci/gitlab-ci.yml`](../ci/gitlab-ci.yml); the [Jenkinsfile](../ci/Jenkinsfile) is a separate, runtime-unverified path.

## Normal validation

Branch, Merge Request and `main` pipelines run applicable lint, unit-test, Terraform validation, package, filesystem scan, Helm and monitoring checks. The exact job set depends on CI rules. Ordinary validation does **not** select `docker-build`, `trivy-image`, `docker-push` or `gitops-update`. On `main`, `sonarqube-availability` reports whether SonarQube is configured; a successful availability job is **not** a Quality Gate pass. When either SonarQube variable is present, the required `sonarqube` job must run and pass.

The [public main pipeline 2947334170](https://gitlab.com/defo14/production-eks-devsecops-platform/-/pipelines/2947334170) shows 12 successful job statuses on commit `1f089a43a1e3a6adba20b10ee526d977fdcf8746`. That does not validate newer commits or a release; job logs were not inspected for this documentation review.

## Protected-tag release definition

Only a protected `release-vMAJOR.MINOR.PATCH` tag push selects release jobs in YAML. Before release, configure and verify protected tags, variables, runners, branch controls and authorized approvers in GitLab UI. The source-defined sequence is mandatory validation and SonarQube Quality Gate, image build into a saved archive, checksum and Trivy image scan, blocking manual ECR publication of that archive, then a blocking manual GitOps proposal dependent on successful publication. Missing credentials, artifact mismatch and failed scans are intended to fail closed; local [contract tests](../tests/test_ci_gates.py) include mocks, not Runner proof.

`gitops-update` proposes a **Draft Merge Request** modifying `gitops/environments/<env>/app-values.yaml` on a new branch. It does not directly push protected `main` or automatically sync Argo CD. ECR publication, GitOps MR creation and AWS deployment have not been runtime-verified here.

## Jenkins distinction

The Jenkinsfile defines a separate pipeline with a SonarQube Quality Gate. No current Jenkins server run is evidenced. Do not describe Jenkins approval, credentials or promotion as an active GitLab control. See the [runtime backlog](runtime-validation-backlog.md) for safe verification prerequisites.

