# Security and publication handoff — 2026-11-04

**Local checkpoint prepared; public publication remains blocked.**
The owner confirmed that use of the old Grafana credential is unknown or may
still be active. Treat it as compromised. No password was rotated, history
rewritten, remote force-pushed or visibility changed. AWS remains deferred.

## Findings from this pass

- No running/stopped Grafana Docker container was found. The two existing local
  Kubernetes contexts were unreachable. No AWS cluster or remote Grafana service
  was queried; no active Grafana endpoint/administrative access is known.
- A read-only GitLab ref query found four published branches; their commit
  objects were already available locally. The remote is GitLab, not GitHub.
- The full available local history was examined across all refs, including
  remote-tracking/internal refs and commit/tag objects. Before the checkpoint it
  contained 21 commits, 482 unique blobs and 259 trees.
- A generic Trivy history-object secret scan returned zero findings. A separate
  private exact-match check of the known password and encoded form found **two
  historical blob objects**: `monitoring/secrets/grafana-admin-secret.yaml` and
  an old `docs/security.md`. Values were never printed or included in this document.
- Therefore the history is **not clean**, regardless of the generic scanner's
  zero. Deleting only the manifest path would miss the documentation copy.

The [sanitized audit](validation/security-git-hygiene-2026-11-04.json) records
scope/limitations. Ignored, mode-restricted `reports/security-git-hygiene-2026-11-04/`
contains the recovery bundle, history snapshot and raw reports. They contain old
sensitive material and must never be published or added to Git.

## Required order before history cleanup

1. Identify all Grafana accounts/installations and other places where this
   credential was used/reused. Reset/revoke it on the actual service, with the
   correct data store and operator identity. Verify the old login fails and the
   new login works without logging either value; record owner/time/service and
   verification outcome, not credentials. No endpoint is currently available
   here to perform or verify this operation.
2. Store the new credential outside Git; check the proposed tree and its history
   privately for the new value too. Do not paste it into chat, shell arguments,
   screenshots or scanner output.
3. After rotation is confirmed, freeze the selected remote refs and make a fresh
   isolated mirror, retaining the quarantine backup outside publication scope.
   Remove the historical Secret path **and replace the old decoded/encoded
   literals everywhere**, including messages if present, while preserving the
   rest of the documentation. Do not discard validated working-tree evidence.
4. Rescan all rewritten reachable refs/objects with both the generic scanner and
   the known-literal/encoded checks; require zero known occurrences. Review
   binary screenshots/PDFs manually. The post-rewrite check has not happened.
5. Coordinate the exact branches/tags and expected remote OIDs before any remote
   history replacement. Review branch protections, collaborators, hidden refs,
   forks/caches and required host-side cleanup. Do not mirror-push internal
   `refs/codex/*`, private backup refs or unrelated branch deletions.

Grafana's configured initial admin password is set on first run; changing a
Kubernetes Secret/environment value alone is not proof an existing account was
rotated. Use the correct service UI/API or an operator CLI pointed at its actual
database/configuration. [Grafana configuration](https://grafana.com/docs/grafana/latest/setup-grafana/configure-grafana/#admin_password),
[Grafana administration](https://grafana.com/docs/grafana/latest/administration/cli/).

The future isolated rewrite should use a reviewed `git-filter-repo` installation,
path removal plus `--replace-text` (and `--replace-message` where appropriate).
Construct its replacement input privately with restricted permissions; no actual
secret literal belongs in a command or this guide. This command is a **future
example**, not executed or approved for the current main working copy:

```bash
# Only after verified rotation, inside a fresh isolated mirror.
# portfolio_replacements must point to the private, owner-readable expressions file.
git filter-repo --sensitive-data-removal \
  --path monitoring/secrets/grafana-admin-secret.yaml --invert-paths \
  --replace-text "$portfolio_replacements" \
  --replace-message "$portfolio_replacements"
```

Review all known historical paths/renames and replacement variants first.
[git-filter-repo sensitive-data guidance](https://github.com/newren/git-filter-repo/blob/main/Documentation/git-filter-repo.txt)
describes the rewrite/ref side effects. Rotation precedes removal and remote
coordination; [GitHub's cleanup guidance](https://docs.github.com/en/authentication/keeping-your-account-and-data-secure/removing-sensitive-data-from-a-repository)
also explains why old clones/forks and cached references need attention.

## GitHub publication is a later gated action

The local branch/commits are authorized; publication is conditional on removing
sensitive material. That condition is not satisfied. No GitHub repository target
or authenticated GitHub tooling is configured here, and no remote was created,
rewritten, pushed or made public. Once rotation/cleanup are verified, confirm the
GitHub owner/repository and publish only the approved clean branch/history.
A new GitHub remote does not erase sensitive history from the original GitLab.

The three AWS-0104 findings remain visible and block cloud release; they are a
separate issue from credential cleanup. AWS deployment remains pending because
unrestricted worker HTTPS egress has not yet been replaced with validated
restricted/private paths. No AWS identity setup or runtime operation was performed.
