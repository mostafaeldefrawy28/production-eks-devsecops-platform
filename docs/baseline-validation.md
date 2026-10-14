# EKS Platform Baseline Validation

This is a **historical 2026-08-07 baseline**, not the current publication gate. Later [Phase 12 evidence](portfolio-case-study.md#testing-and-validation) used real `promtool` for custom rules and vendor syntax; it does not retroactively make the baseline rule check a pass.

## Run Metadata

- Date: 2026-08-07
- Command: `./scripts/validate.sh`
- Exit code: `0`
- Terraform: `1.15.3`
- Helm: `3.16.2`
- kubectl client: `1.36.1`
- Kustomize: `5.8.1`
- Python: `3.14.4`
- Kubernetes context: Minikube intentionally stopped

## Baseline Results Before Phase 0 Changes

| Check | Result | Evidence |
| --- | --- | --- |
| Terraform format | PASSED | Recursive format check returned clean |
| Terraform init: dev/staging/prod | PASSED | Providers and modules initialized with backend disabled |
| Terraform validate: dev/staging/prod | PASSED | All three configurations reported valid |
| Helm lint: dev/staging/prod | PASSED | Application chart linted with zero failures |
| Helm template: dev/staging/prod | PASSED | Application manifests rendered |
| kube-prometheus-stack render | PASSED | Chart version 54.2.2 rendered for all environments |
| Loki/Promtail render | PASSED | Chart version 2.10.3 rendered for all environments; chart emitted its deprecation warning |
| PrometheusRule extraction | PASSED; syntax NOT VERIFIED | Seven rule groups extracted; `promtool` was unavailable, so syntax could not be checked in this baseline |
| Kubernetes API/dry-run | NOT RUN | Cluster intentionally stopped and API unreachable |
| Maven tests | NOT RUN | `mvn` is not installed in this WSL environment |
| Trivy filesystem scan | NOT RUN | `trivy` is not installed |
| Checkov IaC scan | NOT RUN | `checkov` is not installed |
| AWS plan/apply and runtime tests | NOT RUN | Credentials and billable AWS execution are outside portable baseline scope |

The missing `promtool` was a **tooling blocker for rule syntax**, even though the aggregate baseline script returned exit 0. That script result must not be interpreted as Prometheus syntax validation.

## Post-Change Validation

Phase 0 was validated on the same workstation:

| Check | Result | Evidence |
| --- | --- | --- |
| `./scripts/validate-phase0.sh` | PASSED | Required docs exist, dashboard JSON parses, and Kustomize renders the labeled ConfigMap |
| `./scripts/validate.sh` | PASSED with rule-syntax gap | Exit code `0`; available Terraform, Helm, rule-extraction, and Phase 0 checks passed; no `promtool` syntax check ran in this baseline |
| Live Grafana sidecar discovery | NOT RUN | Kubernetes cluster remains intentionally stopped |

The same Maven, Trivy, Checkov, Kubernetes API, and AWS runtime checks remain NOT RUN for the reasons recorded above.

## Manual Commands for Skipped Checks

Install Maven, Trivy, and Checkov before rerunning their gates. Start Minikube only when live Kubernetes validation is intended:

```bash
minikube start
kubectl cluster-info
./scripts/validate.sh
```

AWS runtime validation requires configured credentials and an explicit cost/permission review:

```bash
terraform -chdir=terraform/envs/dev plan
```

Do not run `terraform apply` from this baseline procedure.
