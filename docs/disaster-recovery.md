# Backup and disaster recovery

> **Current mode (2026-11-04): AWS deployment is intentionally deferred.**
> This is a future design/operations reference. Do not configure an AWS profile,
> log in, run a live AWS plan, provision or destroy cloud resources in this phase.
> Use the [portfolio assessment](portfolio-assessment.md) for current evidence and limitations.

No business RPO/RTO is asserted. Establish acceptable loss and recovery time with
service owners, then measure rehearsals. **Example planning assumptions only:**
RPO ≤15 minutes for persisted work items and RTO ≤2 hours for a single-region
application restore. These are not guarantees, achieved metrics or requirements.
Backups without a restore test are unverified recovery assets.

## Recovery assets and ownership

| Asset | Protection | Recovery/limits |
|---|---|---|
| RDS PostgreSQL | Encrypted automated backups, 7 days dev/staging / 14 prod, deletion protection, retained final snapshot | PITR creates a new instance; validate backup window/latest restorable time in AWS. No cross-region/account copy is configured |
| DB credentials/API token | Secrets Manager recovery window; RDS manages master credentials; restricted app secret separately initialized | Operator must preserve/rotate app identity after restore; app secret is not recreated from Git or Terraform values |
| Terraform state | Private versioned KMS S3 + TLS policy + lockfile + prevent_destroy on bucket/key | Restrict state/KMS roles; keep bootstrap recovery instructions offline. Versioning does not protect against a compromised admin deleting versions/key |
| Kubernetes config | Reviewed Git/Helm/Argo; optional Git remote mirror/backup | Recreate cluster/addons in dependency order and reconcile; Git is not a backup of persistent application data |
| Container artifacts | Immutable ECR tags | Lifecycle only expires untagged images; protect active/rollback tags. Replication/cross-account copies are not configured |
| Monitoring data | EBS PVCs and explicit retention limits | No automated volume snapshots/Velero are configured. Historical metrics/logs may be lost with storage; preserve incident evidence externally if required |

## RDS PITR/snapshot drill

1. Record source DB identifier, engine/parameter version, subnet/SG/KMS settings,
   latest restorable time, app image/schema version and a known work-item ID.
2. Stop writes or place the service into an agreed maintenance state when the
   scenario requires a cutover. Do not restore over a live DB or destroy it.
3. From an authorized operator role, restore into a **new private instance** using
   the approved timestamp (or a chosen snapshot):

   ```bash
   aws rds restore-db-instance-to-point-in-time \
     --source-db-instance-identifier "$SOURCE_DB" \
     --target-db-instance-identifier "$RESTORE_DB" \
     --restore-time "$RESTORE_TIME" \
     --db-subnet-group-name "$DB_SUBNET_GROUP" \
     --vpc-security-group-ids "$DB_SECURITY_GROUP" --no-publicly-accessible
   aws rds wait db-instance-available --db-instance-identifier "$RESTORE_DB"
   ```

4. Verify encryption, network isolation, Multi-AZ setting, parameters, backup
   retention and credential behavior on the restored instance. These may require
   explicit adjustment; do not assume the source's operational settings survived.
5. From private connectivity, use `sslmode=verify-full` to verify schema/Flyway
   history, known record IDs/counts and the restored data-loss boundary. Run an
   isolated app against the restored endpoint with restricted credentials. Do
   not let both test and original apps write to the same restored dataset.
6. Plan/import the restored instance into the owning Terraform address after
   an explicit state-management review, or document the replacement/cutover
   strategy. Do not let a later apply silently revert the endpoint/instance.
7. Change the JDBC hostname in a reviewed GitOps PR, reconcile, and validate API
   token auth, readiness, writes/reads and error rate. Rotate/refresh secrets if
   necessary, rolling pods after environment changes.
8. Measure actual data loss and total recovery time; compare to agreed objectives.
   Retain the source until validation/rollback window closes. Remove only the
   disposable restore after backup/evidence review to stop duplicate charges.

## Cluster loss/rebuild

Re-establish networking/operator access, then plan infrastructure against intact
remote state. Review any replacements. Restore EKS/access/IRSA/EBS CSI, Argo,
storage classes, metrics-server, ESO CRDs/operator and secrets, monitoring, and the
app in that order. Configure the canonical Git repo and environment; wait for
addon/webhook health before syncing dependent resources. Reuse the existing
private RDS endpoint if intact; rebuilding Kubernetes must not replace the DB.

Validate ALB/DNS/certificate, API/DB data, HPA metrics, CNI deny/allow behavior,
logs, dashboard and a delivered test alert. Record what could not be recovered,
particularly PVC-hosted monitoring history.

## State corruption or accidental loss

Freeze all Terraform writes. Verify no active lock holder before considering any
lock intervention. Copy the current state/bucket version to a secure evidence
location, select a known valid prior S3 object version, and restore under an
approved operator procedure. Inspect lineage/serial and actual resources;
`terraform plan` must be reviewed before resuming writes. Do not force-unlock an
active apply or use stale local state to overwrite healthy remote state.

A KMS key outage/deletion or account compromise can make all same-account
backups unavailable. Cross-account state/DB backup copies and a second-region
rebuild are future work requiring explicit retention, residency, budget and
rehearsal decisions. Multi-AZ addresses availability, not regional DR or accidental
data deletion.
