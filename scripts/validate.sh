#!/usr/bin/env bash
set -uo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
FAILURES=0

run_step() {
  local name="$1"
  shift
  echo "==> ${name}"
  if "$@"; then
    echo "ok: ${name}"
  else
    echo "failed: ${name}"
    FAILURES=$((FAILURES + 1))
  fi
}

require_command() {
  command -v "$1" >/dev/null 2>&1
}

cd "${ROOT_DIR}" || exit 1

if require_command terraform; then
  run_step "terraform fmt" terraform fmt -recursive -check terraform
  for env in dev staging prod; do
    run_step "terraform init ${env}" terraform -chdir="terraform/envs/${env}" init -backend=false -input=false
    run_step "terraform validate ${env}" terraform -chdir="terraform/envs/${env}" validate
  done
else
  echo "skip: terraform not found"
fi

if require_command helm; then
  mkdir -p rendered
  for env in dev staging prod; do
    run_step "helm lint ${env}" helm lint helm/platform-app -f "gitops/environments/${env}/app-values.yaml"
    run_step "helm template ${env}" helm template "platform-app-${env}" helm/platform-app -f "gitops/environments/${env}/app-values.yaml" --namespace "platform-${env}" --output-dir rendered
  done

  run_step "helm repo add prometheus-community" helm repo add prometheus-community https://prometheus-community.github.io/helm-charts --force-update
  run_step "helm repo add grafana" helm repo add grafana https://grafana.github.io/helm-charts --force-update
  run_step "helm repo update" helm repo update
  for env in dev staging prod; do
    run_step "kube-prometheus-stack template ${env}" helm template kube-prometheus-stack prometheus-community/kube-prometheus-stack --version 54.2.2 --namespace monitoring -f monitoring/prometheus/kube-prometheus-stack-values.yaml -f "monitoring/prometheus/values-${env}.yaml" --output-dir rendered
    run_step "loki-stack template ${env}" helm template loki-stack grafana/loki-stack --version 2.10.3 --namespace monitoring -f monitoring/loki/loki-stack-values.yaml -f "monitoring/loki/values-${env}.yaml" --output-dir rendered
  done
else
  echo "skip: helm not found"
fi

run_step "prometheus rule syntax" ./scripts/check-prometheus-rules.py monitoring/prometheus/rules-platform-app.yaml monitoring/observability/01-observability-stack-monitoring.yaml
run_step "phase 0 documentation and dashboard provisioning" ./scripts/validate-phase0.sh
run_step "on-prem phase 1 static validation" ./onprem/scripts/validate-static.sh

if require_command kubectl && [ -d rendered ] && kubectl cluster-info >/dev/null 2>&1; then
  run_step "kubectl dry-run rendered manifests" kubectl apply --dry-run=client --validate=false -f rendered
else
  echo "skip: kubectl not found, no rendered manifests, or no reachable cluster"
fi

if require_command mvn; then
  run_step "maven tests" bash -c 'cd app && mvn -B test'
else
  echo "skip: mvn not found"
fi

if require_command trivy; then
  run_step "trivy filesystem scan" trivy fs --severity HIGH,CRITICAL --ignore-unfixed --config security/trivy/trivy.yaml .
else
  echo "skip: trivy not found"
fi

if require_command checkov; then
  run_step "checkov IaC scan" checkov --config-file security/checkov/checkov.yaml
else
  echo "skip: checkov not found"
fi

exit "${FAILURES}"
