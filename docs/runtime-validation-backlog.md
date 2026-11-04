# Runtime Validation and Publication Backlog

> Historical backlog and commit/pipeline snapshot. Current AWS execution is
> intentionally deferred; local Docker/kind results and current sharing limits
> are in the [portfolio assessment](portfolio-assessment.md). The historical
> Grafana credential issue below remains unresolved.

This is a decision backlog, **not a claim that any AWS or release test has run**. Phase 11/12 source and initial portfolio docs are in local commit `b5e878d` and the pushed `phase13/observability-portfolio` branch, while public `main` remains at `1f089a4`; the current documentation-only edits are not committed. Active external promotion of the repository should wait for the security prerequisites below. No task here authorizes cloud spend, secret access, state mutation, or production deployment.

## Security Prerequisites Before Active Outreach

| Priority | Required decision or check | Safe evidence / acceptance condition | Current state |
| --- | --- | --- | --- |
| S0 | Resolve historical Grafana admin credential exposure | Determine, without copying the value, whether the old password was used anywhere; rotate/invalidate it in every affected environment and check for reuse. Record owner, date and confirmation without recording the secret. History cleanup, if desired, is a separate coordinated decision; it does not replace rotation. | **Unresolved**; use unknown, so treat as exposed. Current tree references an existing Secret. |
| S0 | Review proposed publishable tree and history for other secrets and provenance | Use an approved read-only secrets scanner; inspect findings privately and redact logs. Confirm rights to publish code, images, dependencies and client material. | **Not verified** in this review; owner confirmed publication rights, not an independent provenance audit. |
| S0 | Verify GitLab `main` and Merge Request controls | In GitLab UI confirm `main` push/merge/force-push rules, overlapping rules, required approvals if supported, **Pipelines must succeed**, and an actual MR pipeline. Record screenshots or setting names with private values redacted. | `Pipelines must succeed` **not independently confirmed**. |
| S0 | Restrict release identities before any tag/release test | Protect `release-v*` tags; restrict protected variables, protected runners, release environments, CI variable overrides, and MR access to production credentials. Confirm release jobs cannot run from an MR or ordinary `main` validation. | YAML contracts locally tested; UI and runner state **not verified**. |
| S0 | Align published commit with portfolio evidence | Review diff, lockfiles and scanner findings; use an approved MR/publication path and run validation on the exact proposed commit. Record SHA and pipeline URL. Do not attribute [older main pipeline 2947334170](https://gitlab.com/defo14/production-eks-devsecops-platform/-/pipelines/2947334170) on `1f089a4` to local `b5e878d` or these edits. | **Open**; newer branch commit exists, no public pipeline found for it in this review; no commit/push authorized here. |
| S1 | Remove conflicting portfolio statements before sharing | Keep [CI flow](ci-cd-flow.md), [security](security.md), [baseline](baseline-validation.md) and the old nested [intake placeholder](Mostafa-DevOps-EU-Workspace/portfolio/aws-eks-devsecops/README.md) consistent with current source and this case study. | Corrected locally in Phase 14 as documentation-only edits; review before publication. |

The repository is already described as public in the project history; these gates govern **active sharing and new releases**, not retroactive secrecy. The owner confirmed publication rights for project content, but no independent provenance audit is asserted here.

## Optional Production and Runtime Validation

The following tests require a separately approved environment, cost boundary, credentials and rollback plan. An AWS-free local cluster can validate some behavior, but cannot substitute for EKS-specific networking or EBS CSI evidence.

| Area | Smallest useful runtime test | Evidence to retain | Status / dependency |
| --- | --- | --- | --- |
| AWS EKS deployment | After read-only state and cost review, deploy a disposable environment with approved Terraform plan/apply; inspect cluster and add-on health, then clean up under a reviewed procedure. | Sanitized plan summary, versions, timestamps, cluster health and cost window. | **Not tested**; no approval for cloud operations in Phase 13. |
| Node scheduling and recovery | Compare real Node Allocatable/system requests with the capacity model; schedule all Pods, drain one node, and observe rollout/HPA/PDB behavior. | Pod placements, events, pending reasons, recovery times and node/AZ distribution. | **Not tested**; static request budget is not scheduling proof. |
| EBS CSI and PVC binding | Create an isolated PVC using `gp3`/`gp3-prod`; verify dynamic provisioning, attachment, restart and node/AZ behavior. | PVC/PV events and non-sensitive persistence checks. | **Not tested**; Terraform add-on configuration only. |
| Argo CD environment topology | Before any simultaneous monitoring sync, resolve the current same-cluster/same-namespace/same-release collision: choose environment-specific destination clusters or distinct namespaces/release names after reviewing cluster-scoped resources. | Approved environment-to-cluster or namespace mapping, chart-scoping review and safe sync evidence. | **Deployment blocker**, not a prerequisite for an explicitly non-deployed portfolio. |
| NetworkPolicy on EKS VPC CNI | Probe allowed Prometheus/Grafana/Loki paths and denied paths from temporary Pods; include kubelet/node-exporter `hostNetwork` paths. | Redacted connection matrix, CNI version and relevant pod/namespace labels. | **Not tested**; current validator is a static selector model. |
| Prometheus scrape targets and rules | Confirm each ServiceMonitor/PodMonitor selects the rendered Service/Pod, inspect `/targets`, and inject a safe test condition to observe alert state. Investigate the vendor recording-rule duplicate at evaluation time. | Target UP/down records, rule evaluation results and query output without sensitive labels. | **Not tested**; Phase 12 proved syntax, not series existence. |
| Loki log ingestion and retention | Generate identifiable non-sensitive app logs, verify Promtail push/Loki query/Grafana view, then test deletion after an agreed retention period with compatible compactor/storage configuration. | Timestamped ingest/query samples and storage/retention evidence. | **Not tested**; `retention_period` alone does not prove deletion. The pinned Loki stack chart is deprecated; migration needs its own change. |
| Alertmanager notifications | Configure a safe, approved test receiver from secret material; fire a synthetic alert and verify route, deduplication, delivery and recovery. | Sanitized receiver event and Alertmanager status; never include webhook tokens. | **Not tested**; current chart receivers have no live external destinations. |
| Grafana access and credential remediation | Prefer authenticated port-forwarding for a local demo; confirm datasource queries, dashboard provisioning, PVC persistence, and that the old password no longer works where applicable. | Redacted UI/health evidence and rotation confirmation. | **Blocked for outreach by S0**; no public Ingress is required for the demo. |
| SonarQube Quality Gate runtime | On a trusted runner/server, run one passing and one deliberately failing Gate; verify failure prevents later publish jobs. | Exact job URLs, Gate result and downstream job states. | **Not tested**; `main` availability output is not a Gate pass. |
| Jenkins runtime | If a Jenkins server becomes available, set SCM Script Path to `ci/Jenkinsfile`, configure the SonarQube webhook and protected credentials, then test a safe failing Gate without release. | Sanitized build log and stage graph. | **Not tested**; no current Jenkins server established, so defer rather than provision one solely for the portfolio. |
| ECR state ownership and migration | First inventory real backends/accounts/states read-only; compare with [migration plan](ecr-state-migration-plan.md). Execute any import/move/apply only in a later authorized window. | State owner inventory and reviewed no-destroy plans; no state values in portfolio. | **Pending**; `removed` blocks are configuration, not a completed migration. |
| GitLab release path | Only after S0 controls: use a protected test tag and disposable destination to verify image archive checksum, Trivy gate, manual approval, ECR publication and Draft GitOps MR; do not merge promotion automatically. | Pipeline/job URLs, artifact identity, MR link and failure cases. | **Not tested**; observed 12/12 validation jobs on older `main` SHA are a different path. |

## Scope Boundary for the First Portfolio Version

Publish the **design, source evidence, static test results, negative tests, and open risks** once the security prerequisites are closed and the local changes are reviewed. Do not wait for every AWS runtime item merely to tell the engineering story. Conversely, do not label the platform “production-ready,” claim deployed HA, quote performance/cost gains, or imply real notifications and ECR/GitOps promotion until the corresponding runtime evidence exists.

## Publication-Readiness Checklist

- [ ] Historical Grafana credential use/reuse investigated; any active occurrence revoked or rotated, with confirmation recorded **without values**.
- [ ] Approved read-only scan of the proposed public tree and history completed; findings handled privately; publication rights checked.
- [ ] `main` protections, protected release tags/variables/runners, MR approvals and **Pipelines must succeed** confirmed in GitLab UI.
- [ ] Reviewed documentation/source commit is available at the link shared with recruiters; exact SHA and its own pipeline URL are recorded. Older pipeline results are not reused as proof of newer changes.
- [ ] Argo monitoring destination/release collision and vendor rule lint exception remain clearly disclosed.
- [ ] CV/outreach describes a production-style design and static checks, not deployed AWS, verified HA, cost/uptime improvements, or live SonarQube/Jenkins/release execution.
