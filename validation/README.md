# Local runtime validation harness

Only test fixtures are added here; production architecture/environment values are
unchanged. These commands create **local Docker resources only**. They do not
prove EKS, ALB, IAM, ESO, Argo reconciliation or VPC CNI behavior. Do not point
these fault scripts at a shared/production cluster. No new production technology
or AWS resources are introduced by this harness.

## Compose: fresh DB, app, metrics, dashboard, alerts and logs

Requirements: working Docker/Compose, Python 3, image-pull connectivity. Run from
repo root. The stack uses existing pinned monitoring workload versions; running
these legacy versions is not a security-support endorsement. All published
ports bind loopback. The trusted Alloy test collector reads the Docker socket;
a read-only bind does not turn the Docker API into a read-only API. Do not expose
this fixture or use real customer data.

```bash
python3 validation/create-env.py
docker compose --env-file reports/validation-pass/compose.env -f docker-compose.validation.yml build app
# DESTRUCTIVE ONLY TO THIS DISPOSABLE FIXTURE'S DATA: begin a fresh DB experiment.
docker compose --env-file reports/validation-pass/compose.env -f docker-compose.validation.yml down --volumes
docker compose --env-file reports/validation-pass/compose.env -f docker-compose.validation.yml up -d --wait postgres
docker compose --env-file reports/validation-pass/compose.env -f docker-compose.validation.yml exec -T postgres \
  psql -U platform_admin_tests -d platform -At -v ON_ERROR_STOP=1 \
  -c "SELECT count(*) FROM information_schema.tables WHERE table_schema='platform'; SELECT rolsuper,rolcreatedb,rolcreaterole FROM pg_roles WHERE rolname='platform_app';" \
  > reports/validation-pass/empty-database.log
docker compose --env-file reports/validation-pass/compose.env -f docker-compose.validation.yml up -d --wait
python3 validation/check-compose.py
```

The checker requires zero initial app rows, seeds 20 work items, verifies the
single Flyway migration, auth/edge denial, real histogram metrics, Grafana
provisioning and Loki logs. It stops/restarts DB and app containers, checking
readiness/liveness, unchanged app start/restart count for DB recovery, retained
data, edge 503/502, Alertmanager receipt and migration idempotency. It sends no
external alert notifications. Kubernetes dashboard panels have no kube-state
metrics in Compose and are not claimed as validated.

For k6, pass the generated API token through the process environment (never log
it), use `BASE_URL=http://127.0.0.1:18083`, `RATE=50`, `RAMP_DURATION=10s`,
`HOLD_DURATION=40s`, `COOLDOWN_DURATION=5s`, and export the actual JSON summary.
No writes occur during the k6 read workload. With `k6` available on PATH:

```bash
python3 - <<'K6'
import os
from pathlib import Path
import subprocess
fixture = dict(line.split('=', 1) for line in Path('reports/validation-pass/compose.env').read_text().splitlines())
env = os.environ.copy()
env.update(API_TOKEN=fixture['APP_API_TOKEN'], BASE_URL='http://127.0.0.1:18083',
           RATE='50', RAMP_DURATION='10s', HOLD_DURATION='40s', COOLDOWN_DURATION='5s')
subprocess.run(['k6', 'run', '--summary-export', 'reports/validation-pass/k6-compose.json',
                'load-tests/platform.js'], env=env, check=True)
K6
```

See the dated result for achieved RPS/p95/errors rather than treating the
configured rate as measured throughput.

## Local Kubernetes faults

Requirements: verified kind 0.33.0 binary and Docker. The node image was selected
from the official kind release's published image list, not a guessed tag.
The dedicated kubeconfig prevents changing the user's existing contexts.

```bash
kind create cluster --name platform-validation \
  --image kindest/node:v1.36.4@sha256:099e049362a1526b2db71494e1947aae99bd16290d7c895f2b7ea312e3cbfaed \
  --config validation/kind/cluster.yaml --kubeconfig reports/validation-pass/kubeconfig
# Import only the available platform; Docker Desktop's multi-platform index can
# otherwise refer to content that is not present locally.
set -o pipefail
docker image save --platform=linux/amd64 platform-app:validation-20261102 | \
  docker exec -i platform-validation-control-plane ctr --namespace=k8s.io \
    images import --platform=linux/amd64 --snapshotter=overlayfs -
python3 validation/setup-kind.py
python3 validation/check-kind.py
```

Use a newly created cluster so the checker starts with an empty fixture dataset.
It uses the real app Helm chart with two replicas, a restricted PostgreSQL role,
PVC and local non-root/read-only NGINX proxy. It verifies SIGKILL/restart, invalid
readiness and image blocking, rollback, CPU saturation/throttling from cgroup
counters, and no-backend 502/recovery. Bad readiness/image retain old healthy
replicas because the chart's `maxUnavailable: 0` is preserved. Fault rollbacks
are imperative in this disconnected test fixture; they do not prove GitOps
rollback. The CPU test is bounded by the pod's 500m limit and a 15-second load;
there is no HPA/metrics-server, Argo, AWS ALB or policy-enforcing CNI in this test.
The local proxy allows 30 seconds for cold application initialization; this is
not a latency SLO. Record errors during crash instead of assuming zero downtime.

## Security scan and LocalStack image lifecycle

```bash
mkdir -p reports/validation-pass/image-scan-tmp
TMPDIR="$PWD/reports/validation-pass/image-scan-tmp" trivy image --no-progress \
  --timeout 15m --exit-code 1 --severity HIGH,CRITICAL --ignore-unfixed \
  --format json --output reports/validation-pass/trivy-image-patched.json \
  platform-app:validation-20261102
./scripts/scan-source.sh
# Expected to block while unapproved AWS HTTPS egress remains.
# For comparison ONLY: ./scripts/scan-source.sh --include-proposed-egress-exception
AWS_PROFILE=portfolio-lab docker compose -f docker-compose.localstack.yml up -d --wait
AWS_PROFILE=portfolio-lab LOCALSTACK_ECR_MODE=registry ./scripts/localstack-ecr-smoke.sh
```

Registry mode does not call AWS. It proves local build/push/tag-check/pull only,
not Amazon ECR or GitHub OIDC. Real AWS commands must use `portfolio-lab` and
`us-east-1`; the profile must exist and be verified before any plan is called
successful. No `terraform apply` is part of this validation pass.

## Teardown and independent local verification

```bash
kind delete cluster --name platform-validation --kubeconfig reports/validation-pass/kubeconfig
docker compose --env-file reports/validation-pass/compose.env -f docker-compose.validation.yml down --volumes
docker compose -f docker-compose.localstack.yml down --volumes
docker ps -a --filter label=com.docker.compose.project=platform-validation
docker ps -a --filter label=io.x-k8s.kind.cluster=platform-validation
docker volume ls --filter label=com.docker.compose.project=platform-validation
```

Remove the ignored kubeconfig/credential file after evidence capture. Local
images/build caches may be retained; no containers or test DB volumes should
remain running. This cleanup does not inspect the AWS account or prove absence
of other account resources. Real AWS cleanup verification requires the verified
profile and permission to list billable resources.
