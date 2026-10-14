# Phase 10 — local release-hardening evidence

This report describes a local CI configuration change. It is not evidence of a
GitLab release pipeline, ECR push, GitOps Merge Request, or AWS deployment.

## Scope and local evidence

- Working branch: `phase8/p0-p1-review`; baseline was clean at `b53bd7c`.
- GitLab branch pipeline `2947211080` for `d1f6d27` succeeded with 10/10 jobs,
  including the SonarQube availability configuration. This does **not** test the
  `main`-only availability job or a real SonarQube Quality Gate.
- Phase 10 changed `.gitlab-ci.yml`, `ci/gitlab-ci.yml`, `tests/test_ci_gates.py`,
  and this report. The follow-up also updates `README.md` for honest status.
  No merge, deployment, or external release pipeline was triggered by this work.
- Local test command: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest tests.test_ci_gates -v`.
  These tests include mocked rule evaluation and job statuses, not GitLab runtime.
- Final local suite: `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v`
  returned exit code **0** with **19/19 passing**. Negative cases covered
  default/MR/main release exclusion, unauthorized tag, missing or changed image
  artifact, scanner failure, failed/skipped push, absent credentials, and
  direct-to-main GitOps push. Rule/job-state cases are explicitly mocks.
- PyYAML parsed both CI files (exit **0**); POSIX `sh -n` checked the three
  release scripts via tests (exit **0**); `git diff --check` returned exit **0**.
  GitLab CI Lint and GitLab runtime were **not** executed.

## Release boundary

Normal branch, Merge Request, and `main` pipelines run validation only.
Release jobs are present only in a `push` pipeline for a protected tag matching
`release-vMAJOR.MINOR.PATCH`. A variable such as `ENABLE_RELEASE=true` alone
cannot enable them. Protect the `release-v*` tag pattern in GitLab and restrict
creation to Maintainers before using this path. A protected tag must reference
a commit on `main`; the publish job checks this before AWS access.

Release pipeline sequence: validation and SonarQube Quality Gate → Docker build
and checksum → Trivy scan of the saved tar → Helm and monitoring validation →
blocking manual ECR push of that same tar → blocking manual GitOps proposal.
The GitOps job requires the successful push job's dotenv artifact and proposes
a **Draft Merge Request** targeting `main`; it never pushes directly to `main`.
The ECR repository is configured for immutable tags in the Terraform default,
but actual deployed ECR settings have not been verified. Build artifacts expire
after one day; an expired artifact must make the release fail, not be rebuilt
silently after approval.

## GitLab UI checklist — required before publishing this configuration

1. `Settings → Repository → Branch rules`: for `main`, set **Allowed to merge =
   Maintainers**, **Allowed to push and merge = No one**, and disable Force Push.
   Inspect overlapping wildcard rules. The public API previously reported that
   Maintainers still had direct-push permission.
2. `Settings → Repository → Protected tags`: protect `release-v*`; allow only
   Maintainers to create tags. Do not create a release tag during Phase 10.
3. `Settings → CI/CD → Variables`: make `SONAR_TOKEN`, AWS credentials, and
   `GITLAB_TOKEN` protected and masked/hidden where supported. Do not copy values
   into the repository. Scope AWS credentials and `GITLAB_TOKEN` to `release/*`
   so ordinary validation jobs cannot receive them. `AWS_ACCOUNT_ID` is not a
   credential and must be available to release image-build jobs. Disable
   **MR access to protected variables and runners**. Keep CI debug tracing off
   for jobs with tokens.
   Review pipeline-variable override permissions. Scope the GitOps token to the
   smallest repository/MR rights possible; it must create a branch/MR, not push
   protected `main`.
4. `Settings → CI/CD → Runners`: use trusted protected runners for protected-tag
   release jobs and separate unprivileged runners for untrusted MR validation.
   Docker-in-Docker runner privileges require explicit review. If the GitLab
   plan supports Protected Environments, add an authorized release approver.
5. `Settings → Merge requests → Merge checks`: enable **Pipelines must succeed**
   and, if available, require resolved discussions. Configure required approvals
   and Code Owners if the GitLab tier supports them; on Free, approvals may be
   optional rather than an enforced merge block.
6. Create a **Draft MR** from `phase8/p0-p1-review` to `main` only after a
   reviewed commit/push and GitLab CI Lint. Inspect the resulting MR pipeline
   jobs and variable/resource access. Do not auto-merge or enable release tags.

## SonarQube validation when a server is available

1. Confirm the server URL is reachable from a trusted GitLab runner and that
   project key `production-eks-devsecops-platform` exists with the intended
   Quality Gate. Set `SONAR_HOST_URL` and a protected, masked `SONAR_TOKEN` in
   GitLab UI without exposing their values.
2. On `main`, if neither variable exists, the `sonarqube-availability` job
   explicitly reports **NOT CONFIGURED** and the separate `sonarqube` job is
   absent. If either variable exists, `sonarqube` runs and fails unless both
   values work and the Quality Gate passes. Protected-tag release pipelines
   always run `sonarqube`, even when no variables are configured, and fail
   before image publication. Do not describe a green `main` validation
   pipeline without SonarQube as a SonarQube pass.
3. Confirm the scanner waits for the server's Gate result and that a deliberately
   failing Gate fails the job and prevents later release stages. Record the
   actual GitLab job URL and outcome. Local mocks cannot establish this.

## GO / NO-GO

- **Draft MR: conditional GO** after local review, GitLab CI Lint, and
  confirmation that MR pipelines cannot see production credentials. The
  feature-branch pipeline passed, but those MR-specific checks remain open.
- **Merge to `main`: NO-GO** until branch protection, protected variables and
  tags, approvals, current-configuration GitLab pipeline behavior, and Grafana
  credential rotation/exposure are resolved. SonarQube may remain explicitly
  **NOT CONFIGURED** for ordinary validation, but that is not a Quality Gate pass.
- **Release or AWS runtime: NO-GO**. ECR tag immutability, runner privileges,
  GitLab artifact transfer, GitOps MR permissions, and protected-tag authorization
  remain runtime/UI assumptions.
