# AWS pre-deployment review — 2026-11-04

> **Historical pre-deployment analysis; AWS is now intentionally deferred.**
> The current goal is local/static portfolio finalization. No profile setup,
> login, live plan, apply, destroy or resource creation is authorized in this
> phase. Earlier results/cost assumptions below retain their original scope.
> Current status: [portfolio assessment](portfolio-assessment.md).

**Decision: NOT READY FOR AWS APPLY.** This pass performed identity preflight,
local source/security review and public-price research only. No Terraform apply,
AWS resource creation, commit or push was performed. The [machine-readable status](validation/aws-predeployment-status-2026-11-04.json)
records this decision. No new platform features or
production Terraform/Helm settings were introduced.

The platform remains **production-style and locally validated; AWS deployment
pending**. The [Docker/kind record](container-validation.md) preserves the actual
36 Python/6 Java tests, fresh migration, DB recovery without app restart, local
read benchmark and crash recovery with one non-200 response. These observations
are not AWS, zero-downtime or production-performance evidence.

## 1. Validated baseline and checkpoint recommendation

Before today's edits, `git status` showed **54 modified/type-changed files and
93 untracked source files**, on `portfolio/final-review` at
`750214f96ad9ee9c42b6ca6b7fd784f68a8e257f`. No validated files were discarded.
The exact original inventory and per-file hashes are preserved in ignored
`reports/aws-predeployment-2026-11-04/baseline-manifest.json`, alongside a binary
Git patch and `validated-source-checkpoint.tar.gz`. The archive preserves the
changed/new source, including the intentional Prometheus compatibility symlink;
Git HEAD supplies the unchanged files. It is a local recovery checkpoint, not a
commit or off-device backup. Generated credentials/state/reports are not staged.

Recommend a reviewed `production-validation` branch and an atomic baseline
commit, followed by a separate documentation/pre-deployment review commit.
Application, chart, CI and Terraform changes are coupled; do not split them into
arbitrary independently broken commits. Use the saved baseline if reproducing
the exact earlier state; today's audit documentation is a subsequent delta.
Neither branch creation, staging, commit nor push was performed automatically.
Before staging, review the original inventory and current diff; avoid a blind
`git add .`. Any future AWS lab configuration should be a separately reviewed
change after identity is working.

## 2. AWS identity and Terraform plan status

The command actually run today was:

```bash
aws sts get-caller-identity --profile portfolio-lab --region us-east-1 \
  --cli-connect-timeout 10 --cli-read-timeout 15 --output json
```

Ambient access-key, web-identity and container-credential variables were removed
for this process. `portfolio-lab` was explicitly selected, instance metadata
fallback disabled, and no default profile was used. **Exit 255:**

```text
aws: [ERROR]: The config profile (portfolio-lab) could not be found
```

Identity, non-root status, dedicated-role purpose and effective permissions
therefore remain **unverified**. All AWS provisioning work stopped at this gate.
Terraform init/validate/plan were **not rerun against AWS today**. The November 2
backend-free initialization succeeded, but its real staging plan failed on the
same missing profile; it is not a successful plan. Earlier static validation of
six roots and a provider-mocked RDS test remain local evidence only.

Future AWS work would require an administrator-assigned dedicated identity and
verified least-privilege effective permissions, including teardown. It is not
being configured or inspected in the current portfolio-finalization phase.
STS success alone would not prove the role's effective permissions. The earlier
missing-profile result is historical evidence, not a current request to create
credentials or resume cloud work.

## 3. Resource summary: source intent, not a Terraform plan

**Create/change/destroy totals are unknown, not zero.** No successful plan or
account/state inventory exists. The staging example describes these candidates:

| Category | Source intent / unresolved boundary |
|---|---|
| EKS | One managed cluster, Kubernetes 1.36; private API; managed addons and EKS access/IAM/SG resources from the pinned vendor module |
| EC2/nodes | One ON_DEMAND managed node group; desired/minimum 2 `t3.large`, maximum 4; declared 50-GiB node disk setting needs confirmation in the actual launch-template plan |
| VPC | One VPC; three public and three private subnets across three AZs, associated routing and Internet gateway |
| NAT | NAT enabled, `single_nat_gateway=true`: expected one NAT and one EIP; verify expanded resources in plan |
| RDS | Disabled by default. If explicitly enabled: PostgreSQL 17 `db.t4g.micro`, Single-AZ, 20 GiB gp3 with autoscaling ceiling 100 GiB, private subnet/parameter/SG resources |
| Load balancers | No ALB resource directly defined by this environment root. An enabled Kubernetes Ingress/controller can create billable ALBs/target groups/SGs outside this Terraform plan; app ingress currently defaults off |
| Public IPv4 | NAT EIP expected; internet-facing ALB would add at least one address per enabled AZ. Private workers/DB do not need public addresses |
| DNS/certificates | Optional separate DNS root, not invoked here; no domain purchase authorized; no claim of validated ACM/DNS |
| IAM | Cluster/node/OIDC and access resources from vendor module; EBS CSI IRSA; optional ALB controller IRSA (enabled in staging defaults); optional exact-secret application role |
| Secrets Manager | If DB enabled: separately managed application secret container and RDS-managed master secret; secret values initialized outside Terraform |
| Other costs | Vendor defaults may include CloudWatch logs/KMS; EBS CSI PVC volumes, snapshots, secret versions, image storage and controller-created resources need separate inventory |

Inputs: [staging defaults](../terraform/envs/staging/variables.tf),
[staging example](../terraform/envs/staging/terraform.tfvars.example),
[platform composition](../terraform/modules/platform/main.tf),
[RDS configuration](../terraform/modules/rds/main.tf).

The staging example is **not an approved ephemeral lab configuration**. Its tags
use Project=`platform`, Environment=`staging`; Owner/Temporary are absent. Module
local tags can override provider default tags, and node/ASG/volume/controller tag
propagation must be verified. No currently approved configuration meets all four
owner-required tags on every taggable temporary resource:

```text
Project=production-eks-devsecops-platform
Environment=portfolio-validation
Owner=Mostafa-ElDefrawy
Temporary=true
```

## 4. AWS-0104: all three findings traced

The unfiltered Trivy 0.76.1 scan was rerun today and exited **1**: exactly three
CRITICAL AWS-0104 findings; zero reported fixed HIGH/CRITICAL dependency or secret
findings under the existing scan scope. The proposed ignore file was not loaded.
[Machine-readable finding traces](validation/aws-0104-review-2026-11-04.json)
retain the complete occurrence chains from this scan.

Rule: unrestricted public egress should be limited to explicitly required
addresses/ranges. The finding is about destination scope, not whether a selected
port is common. [Aqua rule](https://avd.aquasec.com/misconfig/aws/ec2/aws-0104/).

| Finding | Environment entry point | Affected expanded resource | Trigger |
|---|---|---|---|
| dev | `terraform/envs/dev/main.tf:30–54` | `module.platform.module.eks.module.eks.aws_security_group_rule.node["egress_https"]` | `terraform/modules/eks/main.tf:43–50`, especially CIDR at line 49 |
| staging | `terraform/envs/staging/main.tf:30–54` | Same address in the separate staging root/state | Same shared rule |
| prod | `terraform/envs/prod/main.tf:30–54` | Same address in the separate prod root/state | Same shared rule |

The scanner's displayed file is the pinned vendor module
`terraform-aws-modules/eks/aws/node_groups.tf`, rule lines 230–252, CIDR lookup at
**line 247**. Its `Resource=module.platform` summary is not the leaf rule name.
The occurrence chain resolves through `terraform/modules/platform/main.tf:32–47`
and `terraform/modules/eks/main.tf`, reaching the environment root. Remediate the
shared source input; do not edit downloaded vendor files or treat the three
reports as unrelated issues.

For **each** finding: the source is worker hosts/kubelet and pods using the node
SG, destination **0.0.0.0/0**, protocol **TCP**, destination port **443**. The rule
permits arbitrary IPv4 destinations from a compromised source, including data
exfiltration or command-and-control. All three are **true positives**. NAT does
not restrict destination identity; HTTPS does not establish a trusted recipient.
No evidence establishes the necessity of arbitrary IPv4 egress in any environment.
TCP/443 does not require TLS or inspect a hostname.
The preferred remediation and exception assessment below apply to every row.

The pinned [vendor node-group composition](https://github.com/terraform-aws-modules/terraform-aws-eks/blob/v20.37.2/node_groups.tf)
passes the custom node SG and defaults `attach_cluster_primary_security_group`
to false. This source review does not establish actual ENI/SG attachments in
AWS; verify additive rules on every attached SG rather than assuming a narrowed
node rule would override another SG.

The app's `externalApiUrl` is returned as configuration by `PlatformController`;
the present application source does not invoke it as an HTTP client. Its runtime
paths are inbound HTTP plus PostgreSQL. Image pulls happen on the host and are
not prevented by the app pod's DNS/DB-only NetworkPolicy. That policy is optional,
needs an enforcing CNI and was not tested on AWS. Other additive SGs/policies also
need inspection; the port guard alone is not a destination or runtime boundary.

## 5. Preferred remediation: eliminate the broad rule

This is a proposed security remediation, not newly provisioned architecture.
Do not simply remove 443 and assume image pulls/controllers/Argo still work.

| Required flow / source | Restrictable destination | Preferred control / remaining work |
|---|---|---|
| Worker image manifest/auth | Regional `ecr.api` and `ecr.dkr` | Interface endpoints with private DNS; endpoint SG inbound from worker SG on 443 and worker egress to that endpoint SG; scoped endpoint/IAM policies |
| Worker image layers | S3 ECR layer bucket in us-east-1 | S3 gateway endpoint/routes; regional S3 managed prefix list for SG 443 and bucket-scoped endpoint policy; S3 alone does not replace ECR API/DKR |
| CNI and EBS CSI | Regional EC2 API | `com.amazonaws.us-east-1.ec2` interface endpoint, endpoint SG/policy restrictions |
| IRSA controllers/ESO | Regional STS | `com.amazonaws.us-east-1.sts`; configure regional SDK endpoint so calls do not keep using global STS |
| ESO DB secret read | Regional Secrets Manager | `com.amazonaws.us-east-1.secretsmanager`, exact-secret role/policy; RDS JDBC remains private TCP/5432 to DB SG |
| ALB controller, if tested | Regional ELBv2 API | `com.amazonaws.us-east-1.elasticloadbalancing`; verify selected controller API dependencies and unused WAF/Shield features rather than assuming every optional API has a private path |
| CloudWatch callers, if present | Regional Logs | `com.amazonaws.us-east-1.logs`; inventory actual callers rather than creating unused endpoints |
| EKS Pod Identity, only if used | EKS Auth API | `com.amazonaws.us-east-1.eks-auth`; installed agent alone is not proof a workload uses it |
| OIDC bootstrap inside VPC, if needed | Cluster OIDC discovery | Evaluate current `oidc-eks` endpoint support/private DNS; this is separate from STS. An operator running outside the VPC is a different source/path |
| Kubernetes API / DB | Private cluster SG / DB SG | Preserve existing private 443/5432 paths; avoid public-CIDR substitutes |
| Public third-party images | Existing quay/Docker Hub/registry.k8s.io image dependencies | Mirror required exact images into ECR with provenance/digest checks; mirror chart values and system/controller image dependencies, not just the app |
| Argo Git/Helm source retrieval | Configured GitLab, prometheus-community.github.io, grafana.github.io, metrics-server Helm hosts (and any selected GitHub source) | No private source path is configured. Mirror/vendor approved content behind private connectivity, or separately review a destination-filtering egress path. AWS service endpoints alone do not solve public Git/Helm access |

AWS documents these private-cluster dependencies and regional STS behavior in its
[private EKS guide](https://docs.aws.amazon.com/eks/latest/userguide/private-clusters.html).
ECR pulls require the [API/DKR and S3 paths](https://docs.aws.amazon.com/AmazonECR/latest/userguide/vpc-endpoints.html).
S3 gateway routing can use a [service prefix list with no gateway-endpoint fee](https://docs.aws.amazon.com/vpc/latest/privatelink/vpc-endpoints-s3.html).

A standard SG accepts IP/CIDR, SG and prefix-list references, not arbitrary FQDN
allow rules. Resolve-once IPs for public CDN-backed registries/Git are unstable.
A customer prefix list is useful only for genuinely maintained stable ranges;
there is no catch-all trusted AWS-service prefix list that closes every API or
public Git path. A restrictive application NetworkPolicy complements node/endpoint
controls but does not fix kubelet/host egress. Verify all attached SGs and the
actual enforcing CNI. [SG rule semantics](https://docs.aws.amazon.com/vpc/latest/userguide/security-group-rules.html).

Completion order: inventory selected runtime flows → mirror/package required
content → cost and review endpoint/private source paths → configure SG/endpoint
policies/private DNS/routes → remove public `egress_https` and proposed ignore →
update the guard to require the new private controls → run the unfiltered scan
plus real allow/deny tests for images, controllers, secrets and source retrieval.
Unrelated public destinations must fail from both a representative pod and node
context. A scan pass alone will not prove reachability or CNI enforcement.

No production HCL was altered to hide the findings, no transient IP allowlist was
invented, and no firewall/proxy product or other new platform feature was added.

## 6. Exception assessment and expiry

**Do not approve the proposed exception. Necessity is not established.** The
unchanged configuration relies on outbound dependencies, but that does not prove
that all IPv4 destinations are necessary. First pursue the remediation above.
The normal publication gate is already blocked, even before the expiry date.

| Required exception field | Current assessed value |
|---|---|
| Source | All worker hosts and traffic using their shared SG; not app-only |
| Destination/protocol/port | `0.0.0.0/0`, TCP/443; intended AWS/registry/Git destinations do not constrain actual enforcement |
| Technical justification | Current public image pulls, selected AWS APIs and source retrieval need functioning outbound paths; no inherent need for every IPv4 destination |
| Security impact | Arbitrary recipient/exfiltration access; TLS or NAT is not a destination allowlist |
| Compensating controls | Default all-port recommended rule disabled; source HCL port/rule guard and negative tests; optional app isolation. No AWS traffic evidence or destination enforcement has been established |
| Owner / approval | Project-owner review required; no independent security approval claimed |
| Expiry | 2026-12-02, a 30-day administrative window from the 2026-11-02 proposal, not an AWS/API/certificate requirement |
| Removal | Replace actual paths, remove the public rule and proposal, update guard, unfiltered scan and positive/negative runtime probes |

Expiry does **not** revoke an AWS SG rule, delete infrastructure or stop billing.
If a comparison scan loads the proposal, an expired entry should no longer hide
the finding; no claim is made that expiration was time-travel tested. The primary
scan never loads it and remains blocked now. No automatic extension is justified.
The [ADR](architecture-decisions/008-bounded-https-egress.md) records the original
proposal and closure steps; this review supersedes any implication that a filtered
scan is a clean publication gate.

## 7. Cost risk: planning model, not apply approval

Research date: 2026-11-04; us-east-1; USD; no credits/free-tier assumptions,
reservations, Savings Plans, paid certificates or domain purchases. Public-price
lookups require no account credentials and created no account resources.
Kubernetes 1.36 is listed in standard support, ending 2027-08-02; region/AMI/addon
availability still needs account preflight. [EKS version calendar](https://docs.aws.amazon.com/eks/latest/userguide/kubernetes-versions.html).

The following is an **illustrative four-hour scenario**, not a Terraform plan:
2 t3.large workers, one NAT, an explicitly enabled small Single-AZ DB, one
hypothetical ALB at 1 LCU, and three public IPv4 addresses (one NAT, two ALB).
Actual full lifetime includes provisioning and teardown, not just testing.

| Component | Rate / arithmetic | 4-hour fixed subtotal contribution |
|---|---|---:|
| Standard EKS | $0.10/cluster-hour | $0.4000 |
| 2 × Linux t3.large | 2 × $0.0832/hour | $0.6656 |
| 1 NAT | $0.045/hour, processed bytes extra | $0.1800 |
| 1 PostgreSQL db.t4g.micro, Single-AZ | $0.016/hour, storage/credits extra | $0.0640 |
| 1 hypothetical ALB at 1 LCU | $0.0225/hour + $0.008/LCU-hour | $0.1220 |
| 3 public IPv4 addresses | 3 × $0.005/hour | $0.0600 |
| **Selected fixed components only** | **Not a total bill** | **$1.4916** |

Rates: [EKS](https://aws.amazon.com/eks/pricing/),
[EC2 Linux us-east-1 public rate data](https://b0.p.awsstatic.com/pricing/2.0/meteredUnitMaps/ec2/USD/current/ec2-ondemand-without-sec-sel/US%20East%20%28N.%20Virginia%29/Linux/index.json),
[RDS regional public catalog](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonRDS/current/us-east-1/index.json)
(actual `InstanceUsage:db.t4g.micro` SKU `9HPEGXQTDDGH53C9`, not unused reservation capacity),
[VPC/NAT/IPv4](https://aws.amazon.com/vpc/pricing/),
[ALB](https://aws.amazon.com/elasticloadbalancing/pricing/).

Excluded from that subtotal: node/PVC/DB storage, snapshots, autoscaled DB
storage, surplus CPU credits, ECR images, log ingestion, secret/KMS/S3 requests,
NAT bytes, cross-AZ/internet transfer, tax, time overruns, retained assets and
existing account spend. For illustration, allow **$5 extra** for these unknowns:
$6.49 at four hours is a planning allowance, **not a verified upper bound**.
No claim is made that this estimate enforces the hard $20 total limit.
A future plan must quantify the exclusions and leave teardown headroom.
At 4 rather than 2 workers, EC2 adds $0.6656 over four hours; extended-support EKS
would add $2.00 over four hours. Do not silently scale or extend the experiment.

Endpoints are not automatically cheaper: seven interface endpoints in one AZ at
a $0.01/endpoint-ENI-hour example rate cost $0.28 over four hours, versus $0.84
across three AZs, plus data/cross-AZ charges. That count is illustrative; exact
service selection must follow the dependency inventory. S3 gateway has no hourly
endpoint fee. [PrivateLink pricing](https://aws.amazon.com/privatelink/pricing/).
Avoid adding Network Firewall or other expensive services for this portfolio lab.

A cheaper temporary configuration could test one adequately sized worker, small
Single-AZ DB, mirrored images/private AWS paths and a locally supplied Helm chart,
without ALB/DNS or public Git retrieval. That would validate a narrower EKS/DB
scope, not GitOps/ALB/HA. EKS still needs subnets in multiple AZs even with one
worker. Do not assume a single t3.medium can hold the full observability stack;
use measured requests/daemonset/surge headroom. These are alternatives for a
future reviewed lab configuration; production architecture remains unchanged.

Cleanup blockers in current source: RDS deletion protection defaults true;
`skip_final_snapshot=false` forces a retained final snapshot; application secret
has a 30-day recovery window; bootstrap state/KMS have `prevent_destroy` and are
not disposable lab infrastructure. Vendor-created log groups/KMS and controller
PVC/ALB assets need inventory too. A future plan must explicitly resolve owned
retention and teardown without weakening production defaults. Budget alerts
cannot stop billing. If a justified upper estimate including cleanup can exceed
$20, **do not provision**.

## 8. Deployment readiness and every current blocker

**NOT READY FOR AWS APPLY.**

1. `portfolio-lab` absent: identity, non-root status and dedicated least-privilege
   permissions are unverified; no access to inspect existing account resources.
2. No successful AWS plan, reviewed create/change/destroy list, state/backend
   ownership check or proof that existing resources will not be replaced.
3. Three true-positive public-egress findings; no private/restricted replacement
   paths, unfiltered security gate pass or actual positive/negative traffic tests.
4. No approved ephemeral configuration with required tags/propagation, bounded
   capacity, optional DB scope, verified AMI/addon choices and cleanup behavior.
5. No plan-complete cost estimate or verified current spend/cleanup headroom under
   $20. Four-hour example arithmetic cannot replace those checks.
6. No finalized deletion/retention procedure for RDS protection/final snapshots,
   PVCs, secrets, vendor KMS/logs and controller-created ALBs/EIPs. No known
   administrative path to the private EKS endpoint for validation/cleanup.
7. Source image/repository/bootstrap placeholders and canonical Git source need
   real reviewed inputs for the selected test scope. ALB/HTTPS/ESO/GitOps may only
   be claimed if included and actually exercised; no domain purchases authorized.
8. The validated local changes are preserved but not yet committed/reviewed as a
   clean checkpoint. Commit/push were explicitly left to the owner.
9. **No authorization to apply in this phase.** Even after technical blockers
   close, show the concrete resource/cost/duration/destroy review before seeking
   a separate future apply decision.

After future authorization, independent post-destroy verification must compare
against a pre-run resource baseline and inspect EKS/node groups/ASGs/EC2, NAT,
EIPs/public addresses, ELBv2/target groups, RDS/DB snapshots/backups, EBS/PVCs,
endpoints, owned secrets/ECR/logs/KMS and any DNS records. Use portfolio-lab and
us-east-1 on each API call, account for eventual deletion, and do not delete
unrelated user resources. Terraform destroy exit 0 alone does not prove cleanup.
No apply/destroy sequence is approved for execution while this decision is red.

## Local checks actually rerun today

After restoring the pinned Python dependencies/tool binary into ignored local
paths, all **36 Python tests passed**. The publication boundary test confirms
that the normal scan never loads the proposal and the comparison flag emits its
warning. The actual unfiltered scan, separately, still exits 1 on three findings.
The six Java tests and Docker/kind experiments retain their November 2 runtime
record; they were not rerun for this documentation-only review. No full Terraform
or container pass is newly claimed.

## 9. Current next work: portfolio finalization

Earlier profile/login/live-plan instructions have been withdrawn from this
handoff. Do not execute cloud setup, resource or Terraform plan/apply/destroy
commands in the current phase. No AWS-specific lab configuration is being added.

The [README](../README.md) and [portfolio assessment](portfolio-assessment.md)
distinguish implemented code, local runtime checks, static checks, AWS design
and unexecuted AWS validation. [Checkpoint guidance](git-checkpoint.md) covers
reviewed source/evidence and ignored runtime files without committing/pushing.

A future AWS phase requires a dedicated identity/profile, verified least-privilege
permissions, remediated broad HTTPS egress and an approved ephemeral lab, followed
by separate explicit authorization. The existing $20/region/tag/lifetime limits
remain conditions of any later proposal, not present authority to deploy.
