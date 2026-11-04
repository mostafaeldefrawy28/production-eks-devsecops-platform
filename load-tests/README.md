# k6 methodology

Target only an authorized disposable/staging environment. Record commit/image,
profile, replica/node counts, DB class/pool, path (localhost/port-forward/ALB), test
duration and competing host load. A local smoke run cannot establish EKS capacity.

The arrival-rate script issues bounded reads with connection reuse: status reads,
and one in five per-VU iterations reads persisted work items when `API_TOKEN` is
provided. Seed representative work items separately with the authenticated API.
No writes or cleanup occur in this read test; do not infer write throughput.
At very low load, a VU may execute only one iteration, so per-VU mixing may differ;
inspect tagged endpoint request counts rather than assuming exactly 80/20.

```bash
mkdir -p reports
BASE_URL="https://$APP_HOST" RATE=10 HOLD_DURATION=5m \
  k6 run --summary-export reports/k6-summary.json load-tests/platform.js
# Add API_TOKEN through your secure shell environment for DB reads; do not commit it.
```

Increase rate gradually from an observed baseline. Record achieved RPS,
`http_req_duration` p95, `http_req_failed`, payload `api_failures`, checks and
`dropped_iterations`. Defaults (p95 <750ms, error <1%, no dropped iterations) are
**example engineering gates**, not business SLOs or previously achieved results.
Override `P95_MS`, `RATE`, `MAX_VUS`, `RAMP_DURATION`, `HOLD_DURATION` and
`COOLDOWN_DURATION` to fit the test plan. Dropped iterations indicate the generator
could not sustain configured arrivals; do not call that a passed capacity test.

Observe Prometheus CPU/memory/restarts/replicas and p95/errors, HPA events, node
headroom, DB connections and ALB targets concurrently. Repeat a baseline, a steady
load, and a short overload with a defined stop point. Compare after a rollout or
failure recovery; do not extrapolate a short test to a production SLA. Preserve
actual summaries and sanitized screenshots. [Validation](../docs/production-validation.md)
separates actual local smoke results from unexecuted cloud testing.
