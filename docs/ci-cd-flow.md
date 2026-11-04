# CI/CD and release

> **Current mode (2026-11-04): AWS deployment is intentionally deferred.**
> This is a future design/operations reference. Do not configure an AWS profile,
> log in, run a live AWS plan, provision or destroy cloud resources in this phase.
> Use the [portfolio assessment](portfolio-assessment.md) for current evidence and limitations.

GitHub Actions is the primary new path; GitLab protected-tag CI remains supported
and Jenkins remains a manually configured alternative. No live cloud release is
claimed by the source definitions.

## GitHub validation

`.github/workflows/ci.yml` runs for PRs and main pushes and is reusable by release.
Permissions default to `contents: read`. It validates all Terraform roots with
backend disabled, YAML, workflows, all Helm environments, Alloy, Prometheus rules,
capacity/policy contracts, on-prem static sources, Java lint and tests. A fresh
PostgreSQL 17 service runs the real bootstrap SQL, then Flyway and HTTP
persistence/auth tests connect as the restricted application role.

SonarQube runs on trusted main when configured. Neither URL nor token means an
explicit NOT CONFIGURED result; partial configuration fails. Releases require
both and a successful Quality Gate. Set repository variable `SONAR_HOST_URL` and
repository secret `SONAR_TOKEN`; the runner must reach the server. Pull requests
never receive Sonar credentials in the analysis step.

Trivy filesystem scanning covers dependencies, secrets and misconfiguration.
The normal scan does not load the proposed egress exception. It currently exits
1 on three CRITICAL AWS-0104 findings for public node TCP/443 egress, blocking
publication. The explicit comparison flag is not a release approval; see the
[network review](architecture-decisions/008-bounded-https-egress.md).
The Docker image is scanned before saving it as an artifact. Archive checksum
and Actions artifact integrity protect the handoff. Missing/failed gates prevent
publication; no `continue-on-error` is used. Third-party actions use commit SHAs;
CLI archives use checksums in `tools/ci-downloads.lock`. Tool and base image
updates still require recurring dependency review.

## GitHub release setup

1. Protect `main` with reviewed PRs and required checks; restrict workflow edits.
2. Create environments named **staging** and **prod**, restrict deployments to
   `main`, configure required reviewers/prevent self approval where supported,
   and restrict environment administration. Verify your GitHub plan supports the
   required protection features. Do not use prod if these controls are unavailable.
3. Create/import the account's GitHub OIDC provider with audience
   `sts.amazonaws.com`. Pass its ARN and exact subjects into `terraform/shared/ecr`.
   Trust is StringEquals, without repository/environment wildcards.
4. Set protected environment variables `AWS_ROLE_ARN`, `AWS_REGION`, and
   `ECR_REPOSITORY_URI` (repository URL, no tag). The publisher role can only
   authenticate ECR and upload/read metadata for this repository; it has no EKS,
   IAM management or Terraform permissions.
5. Enable Actions creating pull requests. `contents: write` and
   `pull-requests: write` are confined to the protected publish job.
6. Configure Argo repository URLs for this actual GitHub repository and branch.

Example **legacy-format** subject: `repo:YOUR_ORG/YOUR_REPO:environment:staging`.
For repositories using immutable claims, supply the actual subject including
owner/repo IDs. Inspect the repository's OIDC configuration rather than guessing
or relaxing to `repo:*`. GitHub's [OIDC AWS guide](https://docs.github.com/en/actions/how-tos/secure-your-work/security-harden-deployments/oidc-in-aws)
explains both formats and environment protection.

Dispatch `Publish and propose GitOps promotion` from `main`, select staging or
prod, pass all gates, approve the protected environment, then review its Draft PR.
The workflow publishes the scanned archive, without rebuilding it, using an
immutable `sha-COMMIT-RUN-ATTEMPT` tag. Re-running creates a new tag. ECR is not
created by CI. Merge of the promotion PR is the deployment decision.

PRs created by the built-in GITHUB_TOKEN do not automatically trigger another
Actions run. Review the release run and run the desired validation manually, or
use a restricted GitHub App installation token and adapt the promotion job if
automatic PR checks are required. Do not disable required checks to merge a bot
PR. Publication/PR creation is not proof that Argo or the application is healthy.

## Alternatives

The root GitLab include retains its protected `release-vMAJOR.MINOR.PATCH`
manual publish and Draft MR flow, with archive hashing and mandatory release
SonarQube. It currently uses protected AWS access-key variables; the new GitHub
path avoids those with OIDC. Migrate GitLab separately if it is selected long-term.
Legacy GitLab/Jenkins tests omit PostgreSQL integration unless a disposable DB
and `PG_TEST_*` values are supplied.

Jenkins retains original lint/test/Sonar/Trivy stages. Promotion now defaults off
and writes a fresh review branch using an askpass credential helper; it never
embeds the token in a push URL. Open a reviewed PR/MR manually. Restrict Jenkins
job execution/credentials separately; its job definition does not reproduce
GitHub environment protection. Do not enable multiple promoters for one env.
