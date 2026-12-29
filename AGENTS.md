# AGENTS.md

## What this repository is

Production EKS DevSecOps Platform: a Spring Boot app (`app/`) with Terraform environments (`terraform/envs/{dev,staging,prod}` over `terraform/modules`) and shared ECR (`terraform/shared/ecr`), the Helm chart `helm/platform-app`, monitoring values and manifests in `monitoring/`, GitOps environments for Argo CD (`gitops/environments/{dev,staging,prod}`), LocalStack for offline AWS, Python validators in `scripts/` and tests in `tests/`.

The repository's own claim discipline is the point of the project: static checks and mock-based CI tests are real, while AWS EKS deployment, protected-tag release and end-to-end observability runtime are explicitly unverified. Keep that split true.

## Hard rules

- Never state or imply that AWS, EKS, ECR, Argo CD or the observability stack ran when it did not. The README and `docs/evidence-matrix.md` carry that distinction; a change that blurs it is a finding.
- GitLab publishing is gated: branch, merge request and `main` pipelines do not push to ECR. Keep the protected `release-vX.Y.Z` tag, quality and security gates, manual publication and separate manual Draft MR for GitOps. Argo CD reads GitHub `main`. Do not assume automatic synchronization from the GitLab mirror.
- Secrets come from CI variables (`SONAR_HOST_URL`, `SONAR_TOKEN`, AWS credentials, `LOCALSTACK_AUTH_TOKEN`). No credential, account id, kubeconfig or `.tfstate` in Git.
- `make validate` is the portable gate. If a check needs a tool that is missing, it must report as skipped, not as passed.
- SonarQube is reported honestly: unset variables mean "not configured", never "passed".
- Do not run `terraform apply`, deploy to EKS or create cloud resources without the user's explicit go-ahead.

## Commands

- `make help` lists every target. The ones that matter for a change:
- `make validate` → `./scripts/validate.sh` (portable validation: terraform fmt/validate where available, helm lint/template, prometheus rules, python validators, trivy fs)
- `make app-test` → Java unit tests; `make app-package` → Spring Boot jar
- `make helm-lint`, `make helm-template`, `make monitoring-template`, `make prometheus-rules`
- `make docker-build`, `make docker-smoke`, `make docker-logs`
- `make terraform-fmt`, `make terraform-validate` (three environments), `make trivy-fs`
- `make localstack-up`, `make localstack-ecr-smoke` (no AWS credentials needed)
- Python checks directly: `python3 scripts/validate-capacity.py`, `python3 scripts/validate-network-policies.py`, and `python3 -m pytest tests/`

## CI and local checks

GitHub is the source of truth. `.github/workflows/ci.yml` validates pull requests and pushes to `main` through `app` (Checkstyle and Maven tests), `terraform` (four roots), `helm-and-monitoring` (dev Helm render, Prometheus rules and observability tests) and `trivy-filesystem`.

On the GitLab mirror, `.gitlab-ci.yml` sets workflow rules and includes `ci/gitlab-ci.yml` for validation, optional LocalStack checks and protected releases.

| Job (in `ci/gitlab-ci.yml`) | Reproduce locally |
| --- | --- |
| `lint`, `yaml-lint` | the linting commands in the job body |
| `unit-test`, `package` | `make app-test`, `make app-package` |
| `terraform-validate` | For each of the four roots, run `terraform init -backend=false -input=false -lockfile=readonly` then `terraform validate` in that directory. |
| `monitoring-rules-validate`, `prometheus-rules-test` | `make prometheus-rules` and, for observability tests, `python3 -m unittest discover -s tests -p 'test_observability.py'` |
| `helm-validate`, `monitoring-helm-validate` | `make helm-lint`, `make helm-template`, `make monitoring-template` |
| `trivy-filesystem`, `trivy-image` | `make trivy-fs`, `make trivy-image` |
| `docker-build`, `localstack-image-pipeline` | `make docker-build`, `make localstack-ecr-smoke` |
| `sonarqube`, `sonarqube-availability` | needs `SONAR_HOST_URL` and `SONAR_TOKEN`; without them the pipeline says not configured |
| `docker-push`, `gitops-update` | release-only and credentialed; do not run locally |

## Code Review Rules

- Any new "validated" or "verified" claim needs the command, the date and whether it ran locally or on a runner. Otherwise it belongs in `docs/runtime-validation-backlog.md`.
- Keep `terraform/envs/*` free of real values. Validate all four roots for module changes.
- Helm and monitoring changes must render: `make helm-template` and `make monitoring-template` cover all environments.
- Prometheus rule changes must pass `make prometheus-rules`; a rule that cannot be parsed is a blocker, not a warning.
- Python validators in `scripts/` are the project's own guardrails. Changing one requires updating `tests/` in the same change.

## Before opening a pull or merge request

Run `$pre-merge-platform-review` for platform changes within its scope.
