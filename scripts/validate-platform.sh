#!/usr/bin/env bash
# Strict, AWS-free acceptance gate. Missing prerequisites are failures, never passes.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
for tool in python3 terraform helm kubectl mvn promtool actionlint; do
  command -v "$tool" >/dev/null || { echo "Missing required tool: $tool" >&2; exit 2; }
done
python3 -c 'import yaml'
python3 scripts/validate-source.py
python3 scripts/check-egress-policy.py
for script in scripts/*.sh; do bash -n "$script"; done
actionlint
terraform fmt -recursive -check terraform
validation_tmp=$(mktemp -d)
trap 'rm -rf "$validation_tmp"' EXIT
mkdir "$validation_tmp/cache"
export TF_PLUGIN_CACHE_DIR="${PLATFORM_TF_PLUGIN_CACHE_DIR:-$validation_tmp/cache}"
mkdir -p "$TF_PLUGIN_CACHE_DIR"
for tf_root in terraform/envs/dev terraform/envs/staging terraform/envs/prod terraform/shared/ecr terraform/bootstrap/state terraform/shared/dns terraform/modules/rds; do
  export TF_DATA_DIR="$validation_tmp/$(echo "$tf_root" | tr / _)"
  terraform -chdir="$tf_root" init -backend=false -input=false -lockfile=readonly -no-color
  terraform -chdir="$tf_root" validate -no-color
  if [ "$tf_root" = terraform/modules/rds ]; then terraform -chdir="$tf_root" test -no-color; fi
done
unset TF_DATA_DIR TF_PLUGIN_CACHE_DIR
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts --force-update
helm repo add grafana https://grafana.github.io/helm-charts --force-update
helm repo update
for environment in dev staging prod; do
  helm lint helm/platform-app -f "gitops/environments/$environment/app-values.yaml"
  helm template platform-app helm/platform-app -f "gitops/environments/$environment/app-values.yaml" > "$validation_tmp/app-$environment.yaml"
  helm template kube-prometheus-stack prometheus-community/kube-prometheus-stack --version 54.2.2 --namespace monitoring -f monitoring/prometheus/kube-prometheus-stack-values.yaml -f "monitoring/prometheus/values-$environment.yaml" > "$validation_tmp/prometheus-$environment.yaml"
  helm template loki-stack grafana/loki-stack --version 2.10.3 --namespace monitoring -f monitoring/loki/loki-stack-values.yaml -f "monitoring/loki/values-$environment.yaml" > "$validation_tmp/loki-$environment.yaml"
done
helm template alloy grafana/alloy --version 1.15.0 --namespace monitoring -f monitoring/alloy/values.yaml > "$validation_tmp/alloy.yaml"
helm template metrics-server metrics-server --repo https://kubernetes-sigs.github.io/metrics-server/ --version 3.13.0 --namespace kube-system > "$validation_tmp/metrics-server.yaml"
helm template external-secrets external-secrets --repo https://charts.external-secrets.io --version 2.14.0 --namespace external-secrets > "$validation_tmp/external-secrets.yaml"
python3 - "$validation_tmp" <<'PY'
import sys
from pathlib import Path
import yaml
for path in Path(sys.argv[1]).glob('*.yaml'):
    for item in yaml.safe_load_all(path.read_text()):
        if item is not None:
            assert isinstance(item, dict) and 'kind' in item and 'apiVersion' in item, path
print('PASS: rendered chart documents are Kubernetes resource mappings')
PY
kubectl kustomize monitoring/rules > "$validation_tmp/rules.yaml"
./scripts/validate-phase0.sh
python3 scripts/check-prometheus-rules.py monitoring/prometheus/rules-platform-app.yaml monitoring/observability/01-observability-stack-monitoring.yaml
python3 scripts/validate-network-policies.py
python3 scripts/validate-capacity.py
python3 -m unittest discover -s tests -v
./onprem/scripts/validate-static.sh
mvn -B -f app/pom.xml clean verify checkstyle:check
