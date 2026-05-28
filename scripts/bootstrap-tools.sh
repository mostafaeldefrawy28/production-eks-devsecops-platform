#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if ! command -v helm >/dev/null 2>&1; then
  cat <<'EOF'
Helm is not installed or not on PATH.

Install one of these ways:
  sudo snap install helm --classic

Or install from the official script:
  curl -fsSL https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash

If Helm is installed in ~/.local/bin, add it to PATH:
  export PATH="$HOME/.local/bin:$PATH"
EOF
  exit 1
fi

echo "Adding Helm repositories..."
helm repo add argo https://argoproj.github.io/argo-helm
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana https://grafana.github.io/helm-charts
helm repo add eks https://aws.github.io/eks-charts
helm repo update

echo "Install Argo CD:"
echo "  kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -"
echo "  helm upgrade --install argocd argo/argo-cd --namespace argocd --wait"

echo "Install AWS Load Balancer Controller after annotating its service account with Terraform output:"
echo "  helm upgrade --install aws-load-balancer-controller eks/aws-load-balancer-controller --namespace kube-system --set clusterName=<cluster-name>"

echo "Install monitoring stack:"
echo "  kubectl create namespace monitoring --dry-run=client -o yaml | kubectl apply -f -"
echo "  helm upgrade --install kube-prometheus-stack prometheus-community/kube-prometheus-stack --namespace monitoring -f ${ROOT_DIR}/monitoring/prometheus/kube-prometheus-stack-values.yaml"
echo "  kubectl apply -f ${ROOT_DIR}/monitoring/prometheus/rules-platform-app.yaml"

echo "Install Loki/Promtail:"
echo "  helm upgrade --install loki grafana/loki-stack --namespace monitoring -f ${ROOT_DIR}/monitoring/loki/loki-stack-values.yaml"
