#!/usr/bin/env bash
set -euo pipefail

AWS_REGION="${AWS_REGION:-us-east-1}"
AWS_ACCOUNT_ID="${AWS_ACCOUNT_ID:-000000000000}"
ECR_REPOSITORY="${ECR_REPOSITORY:-platform-app}"
IMAGE_TAG="${IMAGE_TAG:-localstack}"
APP_DIR="${APP_DIR:-app}"
LOCALSTACK_ECR_MODE="${LOCALSTACK_ECR_MODE:-registry}"
LOCALSTACK_ENDPOINT="${LOCALSTACK_ENDPOINT:-http://localhost.localstack.cloud:4566}"
LOCALSTACK_REGISTRY="${LOCALSTACK_REGISTRY:-localhost:5000}"
IMAGE_URI="${LOCALSTACK_REGISTRY}/${ECR_REPOSITORY}:${IMAGE_TAG}"

export AWS_ACCESS_KEY_ID="${AWS_ACCESS_KEY_ID:-test}"
export AWS_SECRET_ACCESS_KEY="${AWS_SECRET_ACCESS_KEY:-test}"
export AWS_SESSION_TOKEN="${AWS_SESSION_TOKEN:-test}"
export AWS_DEFAULT_REGION="${AWS_REGION}"

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required command: $1" >&2
    exit 1
  fi
}

require_cmd docker
require_cmd curl

echo "Waiting for LocalStack at ${LOCALSTACK_ENDPOINT}..."
for _ in $(seq 1 60); do
  if curl -fsS "${LOCALSTACK_ENDPOINT}/_localstack/health" >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

curl -fsS "${LOCALSTACK_ENDPOINT}/_localstack/health" >/dev/null

if [[ "${LOCALSTACK_ECR_MODE}" == "api" ]]; then
  require_cmd aws
  echo "Using LocalStack ECR API mode. This requires a LocalStack auth token with ECR support."
  echo "Ensuring LocalStack ECR repository exists: ${ECR_REPOSITORY}"
  if ! aws --endpoint-url "${LOCALSTACK_ENDPOINT}" ecr describe-repositories \
    --repository-names "${ECR_REPOSITORY}" >/dev/null 2>&1; then
    aws --endpoint-url "${LOCALSTACK_ENDPOINT}" ecr create-repository \
      --repository-name "${ECR_REPOSITORY}" >/dev/null
  fi

  echo "Logging in to LocalStack ECR registry: ${LOCALSTACK_REGISTRY}"
  aws --endpoint-url "${LOCALSTACK_ENDPOINT}" ecr get-login-password --region "${AWS_REGION}" \
    | docker login --username AWS --password-stdin "${LOCALSTACK_REGISTRY}"
else
  echo "Using local registry mode for AWS-free image push testing."
  echo "Waiting for local registry at ${LOCALSTACK_REGISTRY}..."
  for _ in $(seq 1 60); do
    if curl -fsS "http://${LOCALSTACK_REGISTRY}/v2/" >/dev/null 2>&1; then
      break
    fi
    sleep 1
  done
  curl -fsS "http://${LOCALSTACK_REGISTRY}/v2/" >/dev/null
fi

echo "Building image: ${IMAGE_URI}"
docker build -t "${IMAGE_URI}" "${APP_DIR}"

echo "Pushing image to the target registry"
docker push "${IMAGE_URI}"

echo "Verifying image exists in the target registry"
if [[ "${LOCALSTACK_ECR_MODE}" == "api" ]]; then
  aws --endpoint-url "${LOCALSTACK_ENDPOINT}" ecr describe-images \
    --repository-name "${ECR_REPOSITORY}" \
    --image-ids imageTag="${IMAGE_TAG}" >/dev/null
else
  curl -fsS "http://${LOCALSTACK_REGISTRY}/v2/${ECR_REPOSITORY}/tags/list" | grep -q "\"${IMAGE_TAG}\""
fi

echo "Pulling image back from the registry"
docker pull "${IMAGE_URI}" >/dev/null

echo "LocalStack image pipeline smoke test passed: ${IMAGE_URI}"
