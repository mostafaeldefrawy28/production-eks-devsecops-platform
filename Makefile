SHELL := /usr/bin/env bash

APP_DIR := app
CHART_DIR := helm/platform-app
TF_ENVS := dev staging prod
HELM ?= helm
APP_IMAGE ?= platform-app:local
APP_CONTAINER ?= platform-app-local
APP_PORT ?= 8080

.PHONY: help app-test app-package docker-build docker-run docker-web docker-smoke docker-status docker-logs docker-stop helm-lint helm-template monitoring-template prometheus-rules terraform-fmt terraform-validate validate trivy-fs trivy-image

help:
	@grep -E '^[a-zA-Z_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN {FS = ":.*?## "}; {printf "%-24s %s\n", $$1, $$2}'

app-test: ## Run Java unit tests
	cd $(APP_DIR) && mvn test

app-package: ## Build the Spring Boot jar
	cd $(APP_DIR) && mvn clean package

docker-build: ## Build local container image
	docker build -t $(APP_IMAGE) $(APP_DIR)

docker-run: docker-build ## Run local container in detached mode
	docker rm -f $(APP_CONTAINER) >/dev/null 2>&1 || true
	docker run -d --name $(APP_CONTAINER) -p $(APP_PORT):8080 \
		-e APP_ENVIRONMENT=local \
		-e APP_VERSION=local \
		$(APP_IMAGE)
	@echo "platform-app is running at http://127.0.0.1:$(APP_PORT)"

docker-web: docker-run docker-smoke ## Run, test, and keep app available in browser
	@echo "Open http://127.0.0.1:$(APP_PORT) in your browser"
	@echo "Stop it later with: make docker-stop APP_PORT=$(APP_PORT)"

docker-smoke: ## Smoke test local container endpoints
	@rm -f /tmp/platform-app-readiness.json
	@for i in $$(seq 1 30); do \
		if curl -fsS http://127.0.0.1:$(APP_PORT)/actuator/health/readiness >/tmp/platform-app-readiness.json 2>/dev/null; then \
			break; \
		fi; \
		sleep 1; \
	done
	@test -s /tmp/platform-app-readiness.json
	@cat /tmp/platform-app-readiness.json && echo
	@curl -fsS http://127.0.0.1:$(APP_PORT)/api/status && echo
	@curl -fsS http://127.0.0.1:$(APP_PORT)/actuator/health/liveness && echo

docker-status: ## Show local container status
	@docker ps --filter name=$(APP_CONTAINER) --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'

docker-logs: ## Follow local container logs
	docker logs -f $(APP_CONTAINER)

docker-stop: ## Stop local container
	docker rm -f $(APP_CONTAINER) >/dev/null 2>&1 || true

helm-lint: ## Lint Helm chart
	$(HELM) lint $(CHART_DIR) -f gitops/environments/dev/app-values.yaml
	$(HELM) lint $(CHART_DIR) -f gitops/environments/staging/app-values.yaml
	$(HELM) lint $(CHART_DIR) -f gitops/environments/prod/app-values.yaml

helm-template: ## Render Helm chart for all environments
	$(HELM) template platform-app-dev $(CHART_DIR) -f gitops/environments/dev/app-values.yaml --namespace platform-dev > /tmp/platform-app-dev.yaml
	$(HELM) template platform-app-staging $(CHART_DIR) -f gitops/environments/staging/app-values.yaml --namespace platform-staging > /tmp/platform-app-staging.yaml
	$(HELM) template platform-app-prod $(CHART_DIR) -f gitops/environments/prod/app-values.yaml --namespace platform-prod > /tmp/platform-app-prod.yaml

monitoring-template: ## Render monitoring Helm charts for all environments
	for env in $(TF_ENVS); do \
		$(HELM) template kube-prometheus-stack prometheus-community/kube-prometheus-stack --version 54.2.2 --namespace monitoring -f monitoring/prometheus/kube-prometheus-stack-values.yaml -f monitoring/prometheus/values-$$env.yaml > /tmp/kube-prometheus-stack-$$env.yaml; \
		$(HELM) template loki-stack grafana/loki-stack --version 2.10.3 --namespace monitoring -f monitoring/loki/loki-stack-values.yaml -f monitoring/loki/values-$$env.yaml > /tmp/loki-stack-$$env.yaml; \
	done

prometheus-rules: ## Validate PrometheusRule CRDs
	./scripts/check-prometheus-rules.py monitoring/prometheus/rules-platform-app.yaml monitoring/observability/01-observability-stack-monitoring.yaml

terraform-fmt: ## Format Terraform
	terraform fmt -recursive terraform

terraform-validate: ## Validate Terraform envs after terraform init
	for env in $(TF_ENVS); do terraform -chdir=terraform/envs/$$env init -backend=false && terraform -chdir=terraform/envs/$$env validate; done

trivy-fs: ## Scan repository filesystem
	trivy fs --severity HIGH,CRITICAL --ignore-unfixed .

trivy-image: ## Scan locally built image
	trivy image --severity HIGH,CRITICAL --ignore-unfixed $(APP_IMAGE)

validate: ## Run portable validation script
	./scripts/validate.sh
