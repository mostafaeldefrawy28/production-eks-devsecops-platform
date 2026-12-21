---
name: pre-merge-platform-review
description: Pre-merge review for Production EKS DevSecOps Platform changes touching Terraform, Helm, monitoring rules, GitOps manifests, the Spring Boot image or the GitLab pipeline. Use before opening or updating a merge request, and when asked whether a platform change is safe or properly evidenced. Skip changes limited to application code or documentation with no infrastructure, chart, rule or pipeline impact.
---

# Pre-merge review (EKS platform)

Read-only. Report findings; do not edit files unless asked.

## Inputs

`git diff --stat main...HEAD` plus the diff. Review-worthy paths: `.gitlab-ci.yml`, `ci/gitlab-ci.yml`, `Makefile`, `app/Dockerfile`, `terraform/`, `helm/`, `monitoring/`, `gitops/`, `scripts/`, `tests/`.

## Step 1: run the portable gate first

`make validate` (which is `./scripts/validate.sh`). Record what it ran and what it skipped. Then run the targeted checks the diff makes relevant:

- `make terraform-fmt` and `make terraform-validate`
- `make helm-template` and `make monitoring-template`
- `make prometheus-rules` and `python3 scripts/check-prometheus-rules.py`
- `python3 -m pytest tests/` and `python3 scripts/validate-capacity.py`, `python3 scripts/validate-network-policies.py` when those areas changed
- `make trivy-fs`, `make docker-build`, `make docker-smoke` when the image changed

A skipped check is reported as skipped. Never present a skipped check as a pass.

## Step 2: evidence honesty

- Any new claim of "validated", "verified", "deployed" or "green" must name the command and where it ran. Mock-based CI tests are not runtime proof.
- `docs/evidence-matrix.md` and `docs/runtime-validation-backlog.md` must stay consistent with the change. A new unverified area belongs in the backlog.
- No screenshot, log excerpt or pipeline result is presented as AWS runtime evidence when it came from LocalStack or a mock.

## Step 3: release path

- `.gitlab-ci.yml` workflow rules still allow merge requests, `main` and branch pipelines, and a protected tag only for `release-vX.Y.Z` on a protected ref.
- No job outside the release path pushes an image or updates GitOps.
- The GitOps job still proposes a Draft MR and does not write to protected `main`.
- SonarQube stays honest: missing variables mean "not configured"; a release still requires a passing Quality Gate.

## Step 4: Terraform and GitOps

- No state, `.tfvars` with values, account id, ARN with a real account, or backend config committed.
- Every environment (`dev`, `staging`, `prod`) still validates; a module change that only passes in one is a finding.
- `gitops/environments/*` changes match what the chart actually renders.
- LocalStack-only settings stay clearly local (`localstack*.sh`, `LOCALSTACK_*` variables).

## Step 5: Helm, monitoring, scripts

- Charts render for all environments; `monitoring-template` covers the observability stack.
- Prometheus rules parse and the alert expressions still reference metrics the app or the stack actually exports.
- Grafana/Loki/Alertmanager config changes keep their existing references to secrets as variables.
- A change to a `scripts/validate-*.py` comes with a matching `tests/` update.

## Output

| Severity | Finding | File:line | Why it matters | Suggested fix |

Then one line: `safe to open the PR: yes` or `no`.

Verdict rules: any Critical or High finding means `no`. `make validate` failing or a relevant check not running means `no`, naming what is missing. Otherwise `yes`, listing what ran and what was skipped.
