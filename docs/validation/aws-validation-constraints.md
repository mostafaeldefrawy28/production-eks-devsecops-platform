# Authorized temporary AWS validation constraints

Recorded from the owner's earlier instructions, 2026-11-02. **Superseded current
mode (2026-11-04): AWS deployment is intentionally deferred.** No AWS profile
configuration, login, live AWS plan, apply, destroy or resource creation is
currently authorized. No apply has been performed. The constraints below are
retained for a possible later proposal, not permission to resume it.

- Region: **us-east-1**. AWS CLI profile: **portfolio-lab** only. Never fall back
  to `default`, environment access keys or a root identity.
- Profile must exist and STS identity must be verified as a dedicated
  least-privilege portfolio IAM identity/role. A successful STS call alone does
  not establish all provisioning/cleanup permissions; verify those separately.
- **$20 USD maximum total test budget**, not an hourly allowance. If the proposed
  validation could reasonably exceed it, do not provision. A budget alert alone
  cannot enforce this limit.
- Current scope is documentation/cleanup and local/static checks. The earlier
  permission to attempt a live AWS plan is deferred; any later proposal must
  complete local validation first and receive renewed authorization.
- Before any apply, show the actual plan's resource list, expensive components,
  cost assumptions, expected duration and exact destroy procedure. Current
  instructions do not authorize applying merely because a plan succeeds.
- Target lifetime 2–4 hours; maximum same day. Destroy immediately after tests.
  Prefer minimum practical workers, small Single-AZ RDS, no unnecessary HA; keep
  the cheaper lab configuration separate from the documented production design.
- Every temporary resource must carry these tags:

  ```text
  Project=production-eks-devsecops-platform
  Environment=portfolio-validation
  Owner=Mostafa-ElDefrawy
  Temporary=true
  ```

- No domains, paid certificates, reservations, Savings Plans or commitments.
  Use ACM only when validation needs no purchased domain; otherwise document
  HTTPS/DNS behavior.
- No long-lived access keys generated/committed. Prefer GitHub Actions OIDC for
  CI. Never commit credentials, DB passwords, secret-bearing state or tfvars.
- Destroy all test EKS clusters, workers, RDS, NAT Gateways, ALBs, public IPv4
  addresses and other billable resources. Inspect independent service APIs in
  us-east-1 after destroy, including resources controllers created outside state,
  retained storage/snapshots and failed deletions. Terraform exit 0 alone is not
  proof of an empty account. Use the verified named profile for every check.

Historical preflight: `portfolio-lab` was missing, so STS identity was unverified
and the real staging plan failed. Identity has not been rechecked in the
portfolio-finalization phase. No account-wide absence-of-resources or zero-spend
claim can be made from this environment.
