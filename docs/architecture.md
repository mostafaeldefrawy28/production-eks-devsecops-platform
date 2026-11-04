# Architecture

This is a production-style portfolio foundation. Solid arrows below describe
implemented source relationships; optional services still require real AWS
runtime validation. The original [audit](production-upgrade-audit.md) records the
starting architecture and preserved features.

## AWS infrastructure

```mermaid
flowchart TB
  User[Client] --> DNS[Route 53 alias: optional DNS root]
  DNS --> ALB[ALB + ACM HTTPS]
  TF[Terraform: independent state per environment] --> VPC
  TF --> ECR[Shared encrypted immutable ECR]
  subgraph VPC[VPC across three AZs]
    subgraph Public[Public subnets]
      ALB
      NAT[NAT: one for dev / per AZ for prod]
    end
    subgraph Private[Private subnets]
      Nodes[EKS managed worker nodes]
      App[Application pods]
      RDS[Optional PostgreSQL RDS / encrypted backups]
      Nodes --> App
      App -->|5432 / verify-full TLS| RDS
      Nodes -->|HTTPS outbound| NAT
    end
    API[Private EKS API endpoint]
    Nodes --> API
  end
  ECR -->|Image pull| Nodes
  SM[Secrets Manager: app role credentials + API token]
  SM -->|Exact-secret IRSA| ESO[External Secrets Operator]
  ESO -->|Namespace Secret| App
  DBA[DB administrator] --> Master[RDS-managed master secret]
  Master -. no application role access .-> RDS
```

The public subnets contain the ALB and NAT. Workers have no public IP; DB
`publicly_accessible=false`, with inbound 5432 restricted to the managed node SG.
RDS uses private worker subnets to avoid another subnet tier in this small
portfolio; it can later move into dedicated isolated subnets. Its SG has no
outbound application rules. Worker egress allows internal node traffic, private
control-plane HTTPS, outbound HTTPS and PostgreSQL to private subnet CIDRs.
NetworkPolicies narrow actual application pod paths.

Public EKS API access defaults off. Operators need a VPN, SSM-connected host or
other private path. If explicitly enabled, a nonempty operator CIDR list is
required and `0.0.0.0/0` is rejected. Changing this on an existing cluster requires
verifying operator and Argo connectivity before applying.

One NAT reduces dev cost but introduces an AZ dependency and cross-AZ traffic.
Production defaults retain the existing per-AZ strategy. Without NAT, provide
validated VPC endpoints for ECR API/DKR, S3, STS, Secrets Manager and other used
services plus package/image retrieval; simply disabling NAT is insufficient.

## Delivery and trust boundaries

```mermaid
sequenceDiagram
  participant Dev as Developer
  participant Git as GitHub
  participant CI as Actions validation
  participant Env as Protected staging/prod
  participant ECR as ECR
  participant Argo as Argo CD
  participant EKS as EKS
  Dev->>Git: Pull request
  Git->>CI: Read-only CI, PostgreSQL test service
  CI->>CI: Tests, Terraform, Helm, actionlint, Trivy build/scan
  Dev->>Git: Review and merge
  Dev->>Git: Dispatch release from main
  Git->>CI: Re-run gates; require SonarQube
  CI->>Env: Scanned archive + checksum
  Env->>Env: Required reviewer approval and branch restrictions
  Env->>ECR: OIDC session publishes the same scanned image
  Env->>Git: Draft PR changes only image repository/tag
  Dev->>Git: Review and merge promotion
  Argo->>Git: Read desired state from configured canonical Git URL
  Argo->>EKS: Reconcile Helm resources
```

The ECR publisher cannot mutate EKS or infrastructure. The protected environment
and exact OIDC `sub` are part of the trust boundary; workflow YAML alone cannot
configure required reviewers or branch rules. Application values have one
canonical location under `gitops/environments`; historical chart-local overlays
remain for existing validation users.

Argo applications still identify the original GitLab source. Before selecting
GitHub as canonical, change all application Git URLs to your real reviewed mirror
and configure repository credentials. Otherwise a GitHub promotion would update
an unwatched repository. Keep only one platform promoting a given environment.

## Observability

```mermaid
flowchart LR
  App[Application actuator + HTTP histograms] --> SM[ServiceMonitor]
  SM --> Prom[Prometheus]
  KSM[kube-state-metrics] --> Prom
  Node[node-exporter / kubelet] --> Prom
  Rules[GitOps PrometheusRules] --> Prom
  Prom --> AM[Alertmanager]
  AM --> Receiver[Configured secret-backed receiver]
  Prom --> Grafana[Grafana dashboard]
  Logs[Container stdout + Kubernetes metadata] --> Legacy[Legacy Promtail]
  Logs -. optional replacement .-> Alloy[Alloy via Kubernetes log API]
  Legacy --> Loki[Loki]
  Alloy --> Loki
  Loki --> Grafana
```

Prometheus histograms feed p95 queries. API errors are scoped by namespace; the
no-ready-replicas alert covers the case where a ServiceMonitor has no targets.
A self-monitoring alert cannot detect total loss of Prometheus: add an external
probe/dead-man receiver when preparing a real service.

The existing Loki stack is single-tenant and protected by network access, not
built-in authentication. Alloy is a concrete opt-in collector migration path;
legacy Promtail is not presented as a supported long-term production choice.
The old Loki chart still needs a separate supported-chart/storage migration.

## Persistence and capacity

Default mode serves the original homepage/status and does not require AWS or a
DB. `postgres` mode adds bounded, token-protected CRUD subset: create, get and
list work items. Flyway owns additive schema migrations in the `platform` schema.
The runtime DB role owns only that schema; production should split migration and
runtime credentials before adding destructive migrations.

Each pod has a maximum of five DB connections by default. Budget for HPA maximum
replicas **plus rolling-surge pods**, operational connections and migrations
against the selected RDS `max_connections`. HPA scales pods; this repository has
no node autoscaler. Pending pods require node capacity, not just a higher HPA max.
The existing [capacity model](p0-capacity-model.md) remains the infrastructure
planning contract. Optional Alloy/RDS are additional budgets, not hidden inside
historical profile totals.
