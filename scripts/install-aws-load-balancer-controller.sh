#!/usr/bin/env bash
set -euo pipefail

required_variables=(
  CLUSTER_NAME
  AWS_REGION
  VPC_ID
  ALB_CONTROLLER_ROLE_ARN
  ALB_CONTROLLER_CHART_VERSION
  KUBECTL_CONTEXT
)

for variable_name in "${required_variables[@]}"; do
  if [[ -z "${!variable_name:-}" ]]; then
    echo "ERROR: ${variable_name} must be set." >&2
    exit 1
  fi
done

for command_name in helm kubectl; do
  if ! command -v "${command_name}" >/dev/null 2>&1; then
    echo "ERROR: ${command_name} is required." >&2
    exit 1
  fi
done

if [[ ! "${ALB_CONTROLLER_ROLE_ARN}" =~ ^arn:(aws|aws-us-gov|aws-cn):iam::[0-9]{12}:role/.+ ]]; then
  echo "ERROR: ALB_CONTROLLER_ROLE_ARN is not a valid IAM role ARN." >&2
  exit 1
fi

current_context="$(kubectl config current-context 2>/dev/null || true)"
if [[ -z "${current_context}" ]]; then
  echo "ERROR: kubectl has no current context." >&2
  exit 1
fi

if [[ "${current_context}" != "${KUBECTL_CONTEXT}" ]]; then
  echo "ERROR: current kubectl context does not match KUBECTL_CONTEXT." >&2
  echo "Current kubectl context: ${current_context}" >&2
  exit 1
fi

if [[ "${CONFIRM_CLUSTER_NAME:-}" != "${CLUSTER_NAME}" ]]; then
  echo "ERROR: set CONFIRM_CLUSTER_NAME to CLUSTER_NAME after verifying the kubectl context." >&2
  echo "Current kubectl context: ${current_context}" >&2
  exit 1
fi

helm repo add eks https://aws.github.io/eks-charts --force-update
helm repo update eks

policy_app_version="v3.6.0"
chart_app_version="$(
  helm show chart eks/aws-load-balancer-controller \
    --version "${ALB_CONTROLLER_CHART_VERSION}" \
    | awk '$1 == "appVersion:" {gsub(/\"/, "", $2); print $2; exit}'
)"

if [[ "${chart_app_version}" != "${policy_app_version}" ]]; then
  echo "ERROR: selected chart appVersion does not match the Terraform IAM policy version ${policy_app_version}." >&2
  exit 1
fi

helm upgrade --install aws-load-balancer-controller eks/aws-load-balancer-controller \
  --kube-context "${KUBECTL_CONTEXT}" \
  --namespace kube-system \
  --version "${ALB_CONTROLLER_CHART_VERSION}" \
  --set "clusterName=${CLUSTER_NAME}" \
  --set "region=${AWS_REGION}" \
  --set "vpcId=${VPC_ID}" \
  --set serviceAccount.create=true \
  --set serviceAccount.name=aws-load-balancer-controller \
  --set-string "serviceAccount.annotations.eks\.amazonaws\.com/role-arn=${ALB_CONTROLLER_ROLE_ARN}" \
  --wait \
  --timeout 10m
