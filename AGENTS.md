# AGENTS.md

## What this repository is

Production EKS DevSecOps Platform: a Spring Boot app (`app/`) with Terraform environments (`terraform/envs/{dev,staging,prod}` over `terraform/modules`), Helm charts (`helm/platform-app`, plus `monitoring/prometheus`, `monitoring/loki`, `monitoring/grafana`, `monitoring/alertmanager`), GitOps environments for Argo CD (`gitops/environments/{dev,staging,prod}`), LocalStack for offline AWS, Python validators in `scripts/`, pytest suites in `tests/`, and a documentation set under `docs/` that separates what is verified from what is not. CI is GitLab CI: the root `.gitlab-ci.yml` only sets workflow rules and includes `ci/gitlab-ci.yml`.

The repository's own claim discipline is the point of the project: static checks and mock-based CI tests are real, while AWS EKS deployment, protected-tag release and end-to-end observability runtime are explicitly unverified. Keep that split true.

## Hard rules

- Never state or imply that AWS, EKS, ECR, Argo CD or the observability stack ran when it did not. The README and `docs/evidence-matrix.md` carry that distinction; a change that blurs it is a finding.
- Publishing is gated: normal branch, merge request and `main` pipelines do not push images. A release needs a protected tag matching `release-vX.Y.Z` plus manual approval, and the GitOps job opens a Draft MR rather than touching protected `main`. Do not loosen those rules.
- Secrets come from CI variables (`SONAR_HOST_URL`, `SONAR_TOKEN`, AWS credentials, `LOCALSTACK_AUTH_TOKEN`). No credential, account id, kubeconfig or `.tfstate` in Git.
- `make validate` is the portable gate. If a check needs a tool that is missing, it must report as skipped, not as passed.
- SonarQube is reported honestly: unset variables mean "not configured", never "passed".
- Do not run `terraform apply`, `make localstack-eks-deploy` or anything that creates cloud resources without the user's explicit go-ahead.

## Commands

- `make help` lists every target. The ones that matter for a change:
- `make validate` → `./scripts/validate.sh` (portable validation: terraform fmt/validate where available, helm lint/template, prometheus rules, python validators, trivy fs)
- `make app-test` → Java unit tests; `make app-package` → Spring Boot jar
- `make helm-lint`, `make helm-template`, `make monitoring-template`, `make prometheus-rules`
- `make docker-build`, `make docker-smoke`, `make docker-logs`
- `make terraform-fmt`, `make terraform-validate`, `make trivy-fs`
- `make localstack-up`, `make localstack-ecr-smoke` (no AWS credentials needed)
- Python checks directly: `python3 scripts/validate-capacity.py`, `python3 scripts/validate-network-policies.py`, `python3 scripts/check-prometheus-rules.py`, and `python3 -m pytest tests/`

## CI: what runs, and the local command for each

| Job (in `ci/gitlab-ci.yml`) | Reproduce locally |
| --- | --- |
| `lint`, `yaml-lint` | the linting commands in the job body |
| `unit-test` | `make app-test` or `python3 -m pytest tests/` |
| `terraform-validate` | `make terraform-fmt && make terraform-validate` |
| `monitoring-rules-validate`, `prometheus-rules-test` | `make prometheus-rules` and `python3 scripts/check-prometheus-rules.py` |
| `helm-validate`, `monitoring-helm-validate` | `make helm-lint`, `make helm-template`, `make monitoring-template` |
| `trivy-filesystem`, `trivy-image` | `make trivy-fs`, `make trivy-image` |
| `docker-build`, `localstack-image-pipeline` | `make docker-build`, `make localstack-ecr-smoke` |
| `sonarqube`, `sonarqube-availability` | needs `SONAR_HOST_URL` and `SONAR_TOKEN`; without them the pipeline says not configured |
| `docker-push`, `gitops-update` | release-only and credentialed; do not run locally |

## Code Review Rules

- Any new "validated" or "verified" claim needs the command, the date and whether it ran locally or on a runner. Otherwise it belongs in `docs/runtime-validation-backlog.md`.
- Terraform changes must keep `terraform/envs/*` free of real values, and every module change must still pass `make terraform-validate` in all three environments.
- Helm and monitoring changes must render: `make helm-template` and `make monitoring-template` cover all environments.
- Prometheus rule changes must pass `make prometheus-rules`; a rule that cannot be parsed is a blocker, not a warning.
- Python validators in `scripts/` are the project's own guardrails. Changing one requires updating `tests/` in the same change.
- The release path (protected tag, manual approval, Draft MR) is part of the security story. A change that automates it is a finding.

## Before opening a merge request

Run `$pre-merge-platform-review`.
