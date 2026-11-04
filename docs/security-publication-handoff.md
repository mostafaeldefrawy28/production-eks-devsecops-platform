# Security and history cleanup handoff — 2026-11-04

The owner authorized local history cleanup after the historical Grafana password
was classified as a **DECOMMISSIONED LOCAL CREDENTIAL**. No remote was pushed,
force-pushed, created or made public. AWS deployment remains **not executed**.

## Credential classification and cleanup

Accessible machine/repository checks found no active Grafana instance, configured
external endpoint, surviving Grafana identity database, external database binding,
or current configuration/automation capable of restoring the old credential.
Docker Desktop mounted storage was checked directly; Kubernetes was disabled.
This classification does not claim a live password rotation or global revocation.

Two matching historical blobs were present: the obsolete Secret manifest and an
old security document. Owner-authorized `git filter-repo` cleanup removed
`monitoring/secrets/grafana-admin-secret.yaml` and replaced plaintext/encoded
representations in remaining file content and commit/tag messages. No real
replacement password was introduced. All 14 available refs were processed,
including seven local branches and remote-tracking/internal refs. There were no
tags. The 27 existing commits and the final checkpoint's project tree were
preserved before adding this documentation update. No history was squashed.

The dedicated regression check found zero matching reachable objects after
cleanup, and zero matches in the current index/tree. General secret scanning is
separate: a generic scanner alone previously missed the known credential.
[Post-cleanup results](validation/history-cleanup-2026-11-04.json) records the
rerun validations and scan scope. Earlier dated audits remain unchanged as
historical evidence; their old publication blockers describe the earlier state.

## Private recovery material

Verified recovery bundles, the replacement mapping, original-history exports and
raw scan reports remain private outside the repository under the operator's
local application-data directory. They must never be committed or published.
The original recovery bundle and a fresh all-ref recovery bundle were verified
before rewriting. Retain them until the rewritten repository is independently
verified and safely backed up, then securely remove the obsolete sensitive
backups and rule file. Local reflogs/unreachable objects are not publishable refs;
do not use them or an old clone to restore the removed history.

Generated tools, test data, state, plans, raw reports and credentials remain
ignored. Secret scanning is text-based and does not establish privacy of images,
PDFs or ignored operator files. Historical screenshots are local/on-prem evidence,
not evidence of an AWS deployment. Public sharing must not include private
operator recovery material.

## Future publication and AWS boundaries

Publish only the reviewed portfolio branch to a separately named GitHub remote.
Do not use `--mirror`, `--all`, `--tags` or a force push. No GitHub repository or
remote has been created by this cleanup. A future GitHub publication does not
clean old history on the original GitLab server, collaborator clones or caches.
Those require separately authorized, coordinated cleanup.

Three CRITICAL AWS-0104 findings remain unresolved and unsuppressed; they block
image publication/cloud release. **AWS deployment pending because unrestricted
worker HTTPS egress has not yet been replaced with validated restricted/private
egress paths.** Dedicated identity/least-privilege verification and an approved
ephemeral lab are also prerequisites. No AWS profile configuration, login,
plan/apply/destroy or resource operation was performed.

The k6 result remains a local benchmark, not production performance evidence.
The SIGKILL experiment observed one non-200 request before recovery; no
zero-downtime or AWS runtime claim follows from the cleanup.
