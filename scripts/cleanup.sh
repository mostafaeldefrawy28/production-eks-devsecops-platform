#!/usr/bin/env bash
set -euo pipefail

ENVIRONMENT="${1:-dev}"
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [[ "${CONFIRM_DESTROY:-false}" != "true" ]]; then
  echo "This script destroys AWS resources for environment '${ENVIRONMENT}'."
  echo "Re-run with CONFIRM_DESTROY=true ${0} ${ENVIRONMENT}"
  exit 1
fi

if command -v kubectl >/dev/null 2>&1; then
  kubectl delete -f "${ROOT_DIR}/gitops/argocd/app-${ENVIRONMENT}.yaml" --ignore-not-found=true || true
fi

if command -v helm >/dev/null 2>&1; then
  helm uninstall kube-prometheus-stack --namespace monitoring || true
  helm uninstall loki --namespace monitoring || true
  helm uninstall argocd --namespace argocd || true
fi

if command -v terraform >/dev/null 2>&1; then
  terraform -chdir="${ROOT_DIR}/terraform/envs/${ENVIRONMENT}" init -backend=false
  terraform -chdir="${ROOT_DIR}/terraform/envs/${ENVIRONMENT}" destroy
fi

