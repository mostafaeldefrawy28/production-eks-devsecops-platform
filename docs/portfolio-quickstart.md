# Safe Local Verification Guide

See the [current local/runtime record](container-validation.md) and
[portfolio assessment](portfolio-assessment.md). AWS deployment is intentionally
deferred; the checks below are static and do not establish the runtime results.

This guide checks repository configuration **without AWS credentials, Terraform plan/apply, deployment, CI triggers or image publication**. Run it from the repository root on a reviewed commit and record the exact SHA (`git rev-parse HEAD`) and each command's exit code. A local pass does not prove cluster or release runtime.

## Prerequisites

- Python 3 with the pinned dependencies in `requirements-validation.txt`
  (`PyYAML` and `python-hcl2`) for the test suite and policy/rule scripts.
- Helm 3. The monitoring validators need the locally available `prometheus-community/kube-prometheus-stack` chart version `54.2.2` and `grafana/loki-stack` version `2.10.3`. They may fail if those chart repositories or versions are not already cached; **do not install or download them silently**.
- Terraform for the optional formatting check; no provider initialization is needed for `fmt`.
- `promtool` only for the optional real rule-syntax checks. The wrapper intentionally returns exit 2 if `promtool` is absent. The Phase 12 report used verified Prometheus v2.48.0, but that temporary binary is not a repository dependency.

## Commands that do not deploy

```bash
git rev-parse HEAD
git diff --check
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -v
python3 scripts/validate-network-policies.py
python3 scripts/validate-capacity.py
helm lint helm/platform-app -f gitops/environments/dev/app-values.yaml
helm template platform-app-dev helm/platform-app -f gitops/environments/dev/app-values.yaml --namespace platform-dev > /dev/null
terraform fmt -check -recursive terraform
```

The Python suite includes **mock-based CI contracts and in-memory mutation tests**; its success is not a GitLab or Kubernetes runtime result. The NetworkPolicy and capacity scripts use rendered configuration models, not live packets or Node Allocatable. Repeat Helm commands with the matching `staging` and `prod` value files when checking those profiles.

If an approved `promtool` is already installed locally, run the source rule check:

```bash
python3 scripts/check-prometheus-rules.py monitoring/prometheus/rules-platform-app.yaml monitoring/observability/01-observability-stack-monitoring.yaml
```

The pinned vendor rules need chart rendering and the [documented `--lint=none` syntax-only exception](evidence-matrix.md). Do not report them as strict-lint clean. Terraform `init`/`validate` requires reviewed provider/module dependencies; the [Phase 6 record](p0-static-gate-phase6.md) used pre-staged modules and isolated data directories, so its exact command is **not** an untouched-checkout recipe. CI runs a different `init` procedure on its own commit. Never use the local checks above as evidence of AWS EKS, ECR, SonarQube or release runtime.
