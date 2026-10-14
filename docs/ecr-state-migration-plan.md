# ECR Terraform state migration plan

No Terraform state migration command has been run. The repository does not expose
an active backend configuration or local state that proves which environment, if
any, currently owns the existing ECR repository. The `removed` blocks in the
environment stacks and the new `terraform/shared/ecr` root module are therefore
configuration changes only until an approved state migration is performed.

## Target ownership

One shared Terraform root module, `terraform/shared/ecr`, should own the shared
application repository. The dev, staging, and prod roots should consume its
outputs/configuration and must not each declare the same AWS repository.

## Approved-window procedure

1. Freeze Terraform runs for all four roots and identify each real backend,
   workspace, account, and region. Perform read-only state inventory to establish
   whether zero, one, or multiple states claim the same repository.
2. Save versioned, access-controlled state snapshots and record the repository ARN,
   URL, lifecycle policy, encryption, scan-on-push, and tag-mutability settings.
3. Review a migration transaction appropriate to the finding:
   - one owner: transfer its state address to the shared root;
   - no owner: import the existing repository into the shared root;
   - multiple owners: stop and reconcile the duplicate claims before any apply.
4. Produce plans for the shared root and every environment. The acceptance target
   is ownership-only state movement with no ECR deletion or replacement and no
   unrelated infrastructure change.
5. Apply only in an approved maintenance window, verify the repository identity
   and images remain intact, then retain the snapshots until rollback is no longer
   required.

Do not apply the environment `removed` blocks before the shared state ownership is
ready and reviewed. Do not run `terraform state rm`, `terraform import`, state
push/move operations, or `terraform apply` as part of local validation.

