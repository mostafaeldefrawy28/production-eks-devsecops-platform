#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RENDERED_DASHBOARD="$(mktemp)"
trap 'rm -f "${RENDERED_DASHBOARD}"' EXIT

cd "${ROOT_DIR}"

required_files=(
  docs/current-state.md
  docs/baseline-validation.md
  docs/promtail-to-alloy.md
  monitoring/grafana/platform-app-dashboard.json
  monitoring/grafana/kustomization.yaml
)

for file in "${required_files[@]}"; do
  test -s "${file}"
done

python3 -m json.tool monitoring/grafana/platform-app-dashboard.json >/dev/null
kubectl kustomize monitoring/grafana >"${RENDERED_DASHBOARD}"

rg --quiet '^kind: ConfigMap$' "${RENDERED_DASHBOARD}"
rg --quiet '^  name: platform-app-grafana-dashboard$' "${RENDERED_DASHBOARD}"
rg --quiet 'grafana_dashboard: "1"' "${RENDERED_DASHBOARD}"
rg --quiet 'platform-app-dashboard\.json:' "${RENDERED_DASHBOARD}"

echo "Phase 0 artifacts are structurally valid."
