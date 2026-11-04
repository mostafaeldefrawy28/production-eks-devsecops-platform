# Cost awareness

Nothing in the upgrade was applied to AWS. Costs depend on region, usage,
instance class, storage, transfer and current AWS pricing; no monthly total or
free-tier eligibility is invented here. Create a region-specific estimate with
the [AWS Pricing Calculator](https://calculator.aws/) before provisioning and set
an account budget/alerts. A budget alert does not stop infrastructure billing.

| Driver | Why it costs | Control/trade-off |
|---|---|---|
| EKS control plane | Charged while cluster exists; Kubernetes extended support may cost more | Require an explicit version (new examples: 1.36; old 1.33 was in extended support at audit time) and delete disposable clusters after evidence capture; kind/on-prem lab for daily work |
| Worker EC2/EBS | Minimum node count, instance size, node disks and workload PVCs | Keep the existing measured capacity profiles; account for daemonsets, replicas and rollout surge. HPA does not reduce node count by itself |
| NAT Gateway | Gateway hours, processed data, and possibly cross-AZ traffic | One NAT for dev reduces gateway count but adds AZ dependency/cross-AZ paths; prod retains per-AZ NAT. Compare required VPC endpoint hourly costs before replacing NAT |
| RDS | Instance hours, allocated/autoscaled storage, backup excess, Multi-AZ standby and log export | Disabled until explicitly requested; small dev class/single-AZ, prod optional Multi-AZ. Stop/start has limits and storage remains billable; retain recovery assets intentionally |
| ALB | Load balancer hours and capacity units | Ingress disabled by default. Avoid an ALB per trivial dev service; share only with intentional trust/ownership design |
| Observability | Prometheus replicas/PVCs, Loki logs, retention, Grafana, CloudWatch | Production monitoring profile is deliberately larger than dev. Choose retention from actual incident needs, not compliance claims; monitor ingestion/cardinality |
| State/secrets/DNS | KMS key, S3 versions/requests, Secrets Manager secrets, Route 53 zones/queries | Bootstrap is protected from accidental destroy; it is not free. Keep the state bootstrap separate from disposable environments |
| ECR and transfer | Artifact storage, scans if selected, image pulls and cross-AZ/region transfer | Immutable release tags; expire untagged layers, retain active/rollback images. Schedule reviewed retention for old tagged releases |

## Cheapest useful workflow

Run Java locally, PostgreSQL in local Docker only when exercising persistence,
use the original LocalStack/registry smoke test, and validate Terraform without
backend/AWS credentials. The independent Vagrant/Ansible lab or a kind cluster
can demonstrate GitOps/observability concepts. These alternatives do not prove
EKS/IAM/ALB/RDS behavior; collect that evidence in short-lived staged cloud runs.
Do not install RDS, Redis, ExternalDNS or additional controllers just to list them.

## Before and after a cloud experiment

Review the Terraform plan's node/NAT/RDS counts and storage sizes. Tag resources
with Project/Environment/ManagedBy, record start time and set an experiment budget.
Stop k6 and local containers afterward. Tear down ALB through Kubernetes before
removing its controller, review environment destroy plans, and check for orphaned
NAT/EIPs, load balancers, PVC EBS, RDS/final snapshots and log groups. Preserve
state/KMS, shared ECR and approved backups separately; do not run a global cleanup
against resources shared with another environment.

## Temporary portfolio validation review

AWS execution is intentionally deferred; no profile setup or cloud commands are
part of current portfolio work. For any later separately authorized proposal,
the owner caps the entire us-east-1 experiment at **$20**, with profile
`portfolio-lab`, a 2–4 hour target and same-day teardown. The
[2026-11-04 pre-deployment review](docs/aws-predeployment-review.md#7-cost-risk-planning-model-not-apply-approval)
contains verified public-price references, illustrative arithmetic and its
explicit exclusions. It is not a successful Terraform plan or an approved cost
ceiling. That historical review recorded **NOT READY FOR AWS APPLY**; current
work retains local/static evidence only. No live cost measurement is claimed.
Keep production defaults separate from a future reviewed temporary lab; account
for required tags, RDS deletion protection/final snapshots, endpoint placement,
state/KMS retention and controller resources outside Terraform.
