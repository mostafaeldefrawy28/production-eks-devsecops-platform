# GitOps operations

> **Current mode (2026-11-04): AWS deployment is intentionally deferred.**
> This is a future design/operations reference. Do not configure an AWS profile,
> log in, run a live AWS plan, provision or destroy cloud resources in this phase.
> Use the [portfolio assessment](portfolio-assessment.md) for current evidence and limitations.

`gitops/environments/{dev,staging,prod}/app-values.yaml` is the canonical workload
configuration. The image chart, environment values and Argo sources must be on
the same reviewed canonical repository/branch. Existing source URLs refer to the
original GitLab repository; update them before selecting GitHub as that source.

## Bootstrap and reconcile

Install Argo CD, review its RBAC/repository credentials, and apply only the chosen
environment's app/monitoring Applications. Every environment is designed for its
own cluster; installing all monitoring Applications into the same namespace would
create competing owners. Monitoring rules now have a dedicated Git source under
`monitoring/rules`; the old Prometheus rule path is a compatibility symlink.

Install metrics-server before relying on HPA. Install the ESO example and wait
for v1 CRDs before enabling database external secrets. Create actual monitoring
receiver/Grafana credentials outside Git before synchronizing their resources.
The database and Alloy examples do not auto-install billable infrastructure.

The existing app/monitoring policies enable automatic sync, prune and self heal.
Therefore **merge is the approval boundary**. Treat a deletion in Git as a real
resource deletion. Restrict Argo administrative access and its project resource
allowlists before offering this platform to multiple teams; current Applications
use the default project for compatibility, not tenant isolation.

## Validation

```bash
argocd app get platform-app-staging
argocd app diff platform-app-staging
argocd app wait platform-app-staging --sync --health --timeout 300
kubectl -n platform-staging rollout status deploy/platform-app --timeout=300s
kubectl -n platform-staging get pods,svc,endpointslices,hpa,pdb
```

Healthy Argo resources do not prove DNS, TLS, ALB targets, actual HTTP responses,
DB data or alert delivery. Validate those separately with [deployment](deployment.md).

## Rollback

Find the reviewed promotion commit and known-good immutable image; inspect its
schema compatibility. Revert through a new branch and PR:

```bash
git switch -c rollback/staging-INCIDENT origin/main
git revert PROMOTION_COMMIT
# Review the diff, run validation and submit the rollback PR/MR.
```

Merge the rollback, watch Argo sync, rollout readiness, ALB target health, API
responses/error rate, and DB reads. Record the recovery time and commit/image IDs.
A previous image must still exist in ECR; retain active and rollback artifacts.
Do not use `kubectl rollout undo` as the lasting fix while self heal is enabled,
as Argo will restore Git's version. During an emergency, authorized operators may
pause automatic sync for the affected app, make a bounded mitigation, then
commit/reconcile the desired state and re-enable automation.

Flyway migrations are forward-only. Never revert a schema migration solely
because the app image rolls back. Use expand/contract changes and compatibility
checks; destructive data recovery is a separate [DR procedure](disaster-recovery.md).

## Secret/config rotation

ConfigMap changes roll pods through the chart checksum. ESO Secret refresh does
not change an existing process environment. After rotating the database password
or API token, commit a new pod annotation (for example a reviewed rotation ID) to
trigger a rollout, then validate old/new credentials and remove obsolete values.
Coordinate role/password rotation to avoid breaking the old pods during rollout.
