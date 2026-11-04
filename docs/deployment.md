# Deployment procedure

> **Current mode (2026-11-04): AWS deployment is intentionally deferred.**
> This is a future design/operations reference. Do not configure an AWS profile,
> log in, run a live AWS plan, provision or destroy cloud resources in this phase.
> Use the [portfolio assessment](portfolio-assessment.md) for current evidence and limitations.

These commands are operator procedures, not evidence of an AWS deployment. No
AWS resources were applied during the upgrade. Review the account, region,
capacity profile and [cost](../COST.md) before planning/applying. Run from repo root.

## Prerequisites

JDK/Maven, Python/PyYAML, Terraform >=1.10 (CI pins 1.15.3), Helm 3, kubectl, AWS
CLI, Git and Argo CLI. AWS account access must be through your normal federated
operator role. A private network route is required to administer the default
private EKS endpoint. An owned public domain/Route 53 zone is optional until HTTPS
is enabled. Terraform provider/module versions and cluster/addon regional
compatibility must be reviewed before the first apply.

## Remote state and existing-state migration

Bootstrap once, with a globally unique bucket name and your actual region:

```bash
terraform -chdir=terraform/bootstrap/state init
terraform -chdir=terraform/bootstrap/state plan \
  -var="bucket_name=$TF_STATE_BUCKET" -var="aws_region=$AWS_REGION" -out=bootstrap.tfplan
terraform -chdir=terraform/bootstrap/state apply bootstrap.tfplan
```

The bucket blocks public access, denies non-TLS, uses a rotation-enabled KMS key
and versioning, and prevents Terraform deletion of the bucket/key. Preserve the
bootstrap local state in an encrypted administrative location, then configure a
`backend.tf` for the bootstrap key and migrate it into the protected bucket.
State is sensitive even though DB passwords are not placed there.

For each root, copy its `backend.tf.example` to ignored `backend.tf`, set the
actual bucket/region, and use a unique key per root/environment. Bucket/default
KMS encryption protects state; restrict state access to the relevant operator
role and keys, including `s3:GetObject`, `PutObject`, bucket list, and
`GetObject`/`PutObject`/`DeleteObject` on the root's `.tflock`. Grant only needed
KMS encrypt/decrypt/data-key rights. CI validation has no state access.

The examples use [S3 native state locking](https://developer.hashicorp.com/terraform/language/backend/s3)
with `use_lockfile=true`; all cooperating clients must use a compatible version.
For an existing DynamoDB-locked backend, do not mix old and new clients during
migration. Coordinate a write freeze, back up state and bucket versions, migrate
clients/backend, test lock contention, then retire the old table separately.

For an existing environment, **before applying this refactor**:

```bash
# On a secured operator machine; the backup contains sensitive metadata.
umask 077
terraform -chdir=terraform/envs/staging state pull > /secure/location/staging-before.tfstate
terraform -chdir=terraform/envs/staging init -migrate-state
terraform -chdir=terraform/envs/staging plan -out=staging.tfplan
terraform -chdir=terraform/envs/staging show staging.tfplan
```

`moved` blocks map VPC/EKS/IAM/EBS CSI into `module.platform`, including nested
addresses. Confirm moves rather than replacements. The ECR `removed` guard is
retained: shared ECR must be imported/managed by its separate root according to
[the existing migration procedure](ecr-state-migration-plan.md). Do not delete or
re-import an active repository blindly. Network endpoint and SG changes are real
behavior changes even when state-address moves are clean.

## Provision the environment

```bash
cp terraform/envs/staging/terraform.tfvars.example terraform/envs/staging/terraform.tfvars
# Edit real region, CIDRs, capacity, cluster version, optional DB and endpoint policy.
terraform -chdir=terraform/envs/staging init
terraform -chdir=terraform/envs/staging plan -out=staging.tfplan
terraform -chdir=terraform/envs/staging apply staging.tfplan
aws eks update-kubeconfig --region "$AWS_REGION" --name "$CLUSTER_NAME"
kubectl get nodes -o wide
```

Repeat independently for prod. With the default private API, execute kubectl and
Argo administration through private connectivity. Public API opt-in requires
`cluster_endpoint_public_access=true` and explicit approved operator CIDRs.

Provision shared ECR separately and set the canonical image repository in the
GitOps environment file. Its repository is immutable; CI tags are unique per
release attempt. RDS is disabled by default. `enable_database=true` creates an
encrypted PostgreSQL 17 instance, private SG/subnet group, backups/log exports,
a managed master secret, an empty application secret container and a scoped IRSA
role. Prod's optional DB defaults Multi-AZ; dev/staging default single-AZ.
Select a supported exact PostgreSQL minor version/class/region after reviewing AWS data.

EKS version is now an explicit required input, preventing implicit multi-minor
upgrades when adopting this refactor. New-cluster examples use 1.36, within
[standard support](https://docs.aws.amazon.com/eks/latest/userguide/kubernetes-versions.html)
on the audit date; the old 1.33 sample had entered extended support. For an
existing cluster, pin its current version first, then review API/addon/node
compatibility and upgrade **one minor at a time** in separate plans. Query the
actual region with `aws eks describe-cluster-versions --region "$AWS_REGION"`.
Rendered legacy monitoring charts are not proof of compatibility with 1.36.

## Cluster addons

Install Argo CD using a reviewed pinned chart version and private/admin access.
Use the existing `scripts/install-aws-load-balancer-controller.sh` with its
required cluster/context/region/VPC/role and chart-version inputs. It verifies
that the controller appVersion matches the existing Terraform IAM policy
(v3.6.0). Do not pick a different version without comparing its upstream policy.

Review/apply `gitops/argocd/metrics-server.yaml`, then explicitly sync it:

```bash
kubectl apply -f gitops/argocd/metrics-server.yaml
argocd app sync metrics-server
kubectl get apiservice v1beta1.metrics.k8s.io
kubectl top nodes
```

Verify CNI NetworkPolicy is enabled, with supported VPC CNI versions/platform
prerequisites. The Terraform addon config enables it; runtime enforcement still
needs positive and negative traffic probes. Kubernetes policy objects alone do
not establish enforcement.

For DB secrets, copy `gitops/argocd/external-secrets.yaml.example` to a reviewed
manifest, apply/sync it, and wait for `externalsecrets.external-secrets.io` and
`secretstores.external-secrets.io` v1 CRDs. ESO needs Kubernetes TokenRequest
permissions for the namespace service account. The service account created by
the workload chart matches the exact IRSA subject in Terraform.

Apply AWS storage classes before monitoring PVCs. Follow existing
[monitoring secret instructions](../monitoring/secrets/README.md) for Grafana and
Alertmanager. Do not install all environment monitoring Applications together.

## Database and secrets

From a secured host with private DB connectivity, download the official
[regional/global RDS trust bundle](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/UsingWithRDS.SSL.html).
The Docker image fetches the global bundle at build time to `/etc/rds-ca`.
Hostname/certificate verification is required for AWS connections:

```bash
curl -fsS https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem -o /tmp/rds-ca.pem
psql "host=$DB_HOST dbname=platform user=platform_admin sslmode=verify-full sslrootcert=/tmp/rds-ca.pem" \
  --password -f scripts/database/bootstrap.sql
```

Obtain the RDS master password through your secured DBA process; do not paste it
into commands/logs. The application IRSA role cannot retrieve that master secret.
In an interactive DBA psql session, run `\password platform_app` and set a strong
password. `platform_app` has no superuser/role/database creation powers and owns
only its `platform` schema. Its own DDL supports the portfolio's Flyway startup
migration. Split migration and runtime roles before adopting destructive schema
changes or multi-team production operation.

Initialize the **application** secret using a temporary protected JSON file;
there is intentionally no `aws_secretsmanager_secret_version` in Terraform:

```bash
umask 077
secret_file=$(mktemp)
export PLATFORM_SECRET_FILE="$secret_file"
python3 - <<'PY'
import getpass, json, os, secrets
from pathlib import Path
Path(os.environ['PLATFORM_SECRET_FILE']).write_text(json.dumps({
    'username': 'platform_app',
    'password': getpass.getpass('Restricted application DB password: '),
    'api_token': secrets.token_hex(32),
}))
PY
aws secretsmanager put-secret-value --secret-id "$APPLICATION_SECRET_ARN" \
  --secret-string "file://$secret_file" > /dev/null
rm -f "$secret_file"
unset PLATFORM_SECRET_FILE
```

Store/distribute the API token through your authorized secret channel. The token
provides a single demonstration trust boundary, not customer/tenant identity.
Merge the database example values into the canonical environment values with the
actual `terraform output -json database` metadata. Set `database.url`, the region,
application secret ARN, IRSA role ARN and **all** DB subnet CIDRs for failover.
The image has the RDS CA path used by the Terraform JDBC output.

Secrets flow: Secrets Manager → namespace-specific IRSA service account → ESO
SecretStore → two Kubernetes Secrets → process environment. Kubernetes Secrets
remain privileged data; restrict secret-reader access and verify EKS at-rest
protection. ESO refreshes do not refresh a running process environment; coordinate
rotation and a reviewed rollout. See [GitOps rotation](gitops-flow.md#secretconfig-rotation).

## HTTPS and DNS

Use `terraform/shared/dns` with the actual region/zone ID/hostname. First apply
with `alb_dns_name=null` to create and DNS-validate the ACM certificate. Set the
resulting ARN and owned hostname in `ingress.certificateArn` and
`ingress.hostname`, then enable ingress. ALB health checks call readiness on the
pod; the `/actuator` listener rule returns 404 to public callers. ACM terminates
TLS at ALB; there is no fictitious Kubernetes TLS secret for this path.

After ALB creation, obtain its DNS name and canonical hosted-zone ID from AWS
ELBv2. Set both inputs on the DNS root, plan/review/apply to create a Route 53 A
alias. This avoids a DNS controller for one application. If adopting ExternalDNS
later, use domain/zone filters, a unique TXT owner ID, upsert-only initially and
IRSA restricted to that hosted zone; remove Terraform ownership of the record
before allowing ExternalDNS to manage it.

Enable the app NetworkPolicy with actual ALB subnet CIDRs and verify target
health/health checks, rather than permitting the ALB controller namespace as the
traffic source. ALB requests originate from the ALB subnet, not its controller.
The public hostname must not expose Grafana, Prometheus, Loki or the Argo API.

## GitOps bootstrap and acceptance

Update every app/monitoring Git repo URL to your canonical repository. Select a
real image tag, install addons, populate external secrets, then apply/sync the
chosen app and monitoring Application. Before accepting deployment:

```bash
argocd app wait platform-app-staging --sync --health --timeout 300
kubectl -n platform-staging rollout status deploy/platform-app --timeout=300s
kubectl -n platform-staging get endpointslices,hpa,pdb
kubectl -n platform-staging get secretstore,externalsecret
curl -fsS "https://$APP_HOST/api/status"
# The public actuator path should return 404, not expose metrics.
curl -s -o /dev/null -w '%{http_code}\n' "https://$APP_HOST/actuator/prometheus"
```

Check ACM hostname/chain, HTTP→HTTPS redirect, ALB healthy targets, DB reads,
authorized/unauthorized API access, HPA resource metrics, positive/negative
network probes, dashboard queries/logs and a delivered test alert. Record commands,
UTC timestamps, environment, commit/image and sanitized outputs in reports.

## Teardown

Stop load generators first. Disable/review Argo application deletion/pruning,
remove ALB/Ingress through Git and wait for controller cleanup before removing
workers/controllers. Preserve data backups and the shared ECR rollback images.
For optional RDS teardown, set a unique `database_final_snapshot_suffix`, review
a change to `database_deletion_protection=false`, verify backup retention and
then review the destroy plan. Do not destroy the state bucket/key or shared ECR
as part of deleting a disposable environment. Monitor for orphan ALB, NAT, EBS,
snapshots, log groups and Elastic IP costs. Existing cleanup scripts are
operator tools; this upgrade did not execute them.
