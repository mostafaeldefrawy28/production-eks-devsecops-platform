# Local portfolio checkpoint

Branch created: **`portfolio/local-validation-final`**.
The owner authorized a local checkpoint split into logical commits. No remote
push, visibility change or history rewrite is part of this checkpoint.
Historical evidence files retain the earlier stages' no-commit snapshots.

## Commit structure

The following six subjects organize the existing validated change set:

1. `feat: harden production-style platform architecture` — Terraform composition,
   optional RDS/DNS/state sources, Helm/GitOps and monitoring configuration.
2. `feat: add resilient database integration and secret management` — application,
   migrations, restricted local bootstrap and Java HTTP/integration tests.
3. `test: add load and failure-recovery validation` — Compose/kind fixtures,
   LocalStack bindings and the k6 workload.
4. `ci: strengthen validation and security pipelines` — GitHub/GitLab/Jenkins,
   source validators, contract tests, tool checksums and ignored-file hygiene.
5. `docs: add runbooks disaster recovery cost and architecture records` — design,
   ADRs, operating procedures and historical evidence boundaries.
6. `docs: finalize locally validated portfolio evidence` — README, sanitized
   evidence, assessment/interview/CV entry, checkpoint and security handoff.

The fixtures precede the CI commit because the strict validator references their
files. Database Terraform belongs to infrastructure composition, while runtime
DB behavior belongs to the application commit. These commits preserve the
integrated validated state without adding a platform feature or executing AWS.
See `git log -6 --oneline` for actual local commit IDs after completion.

## Reviewed files and exclusions

The [checkpoint file inventory](validation/git-checkpoint-files-2026-11-04.json)
is the earlier exact pending-source snapshot; new publication-handoff/CV files
and this pass's metadata are listed by the actual commits. It is historical,
not an assertion that the same files remain uncommitted afterward.

Commit app/SQL/tests, Terraform source/lockfiles/public examples, Helm/GitOps/
monitoring, CI/scripts/checksum locks, validation/load fixtures, public docs and
sanitized result JSON. Keep the intentional Prometheus compatibility symlink.
Public version pins such as `onprem/versions.env` are source, not credentials.

Keep all `reports/`, source-recovery archives/bundles, history-object snapshots,
raw scans, JARs/classes, rendered output, Python/tool/provider caches, live
state/plans/backend bindings/tfvars, credentials, kubeconfig, keys and generated
Secret manifests out of Git. Do not stage private/client correspondence or
unreviewed personal material. Existing screenshot/PDF assets retain their dated
scope and require manual privacy review; no new AWS screenshot is claimed.

## Subsequent history cleanup

The original checkpoint's credential blocker was resolved through the bounded
**decommissioned local credential** classification and owner-authorized history
cleanup. The obsolete Secret file and historical documentation literal were
removed from all available local refs. Commit IDs preceding cleanup have changed;
the six logical checkpoint commits and their project files were preserved.
[Security handoff](security-publication-handoff.md) records the latest checks and
remaining boundaries. No remote was pushed or changed. Earlier dated audits are
historical records, not the current publication decision.

The normal source gate still reports three CRITICAL AWS-0104 findings without
loading the proposal. AWS deployment remains intentionally deferred. No AWS
profile setup, login, live plan/apply/destroy or resource creation was executed.
