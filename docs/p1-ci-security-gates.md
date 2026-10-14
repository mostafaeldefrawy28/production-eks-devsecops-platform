# P1 CI security gates — local evidence

The GitLab and Jenkins pipelines now block publication when Checkstyle, the
SonarQube Quality Gate, Trivy filesystem scanning, Trivy image scanning, or
Terraform validation fails. The GitLab image path is build → scan the saved
image archive → push to ECR. Jenkins already built and scanned before pushing;
its Trivy commands now return a nonzero status when qualifying findings exist.

## Gate contract

| Gate | GitLab CI | Jenkins |
| --- | --- | --- |
| Checkstyle | `checkstyle:check` | `checkstyle:check` |
| Terraform | Four roots, backend disabled, readonly lockfile | Same four roots and flags |
| SonarQube | Required on `main`; waits for Quality Gate | `waitForQualityGate abortPipeline: true` |
| Trivy filesystem | HIGH/CRITICAL with `--exit-code 1` | Same |
| Trivy image | Saved image archive before ECR push | Local image before ECR push |
| ECR push | Later stage after all earlier gates | Later stage after all earlier gates |

The current Trivy policy keeps `--ignore-unfixed`, so unfixed HIGH/CRITICAL
findings are outside this gate. Tightening that policy requires a documented
exception process and actual scan results.
The GitLab YAML lint job also no longer suppresses its exit status.

Root-module `.terraform.lock.hcl` files were reviewed and left unchanged. A
nested `terraform/.gitignore` exposes them to Git; they are currently untracked
and must be reviewed and added to a future authorized commit for CI's readonly
lockfile mode to work. The Terraform module sources still use compatible-version
constraints, so module versions are not yet locked as tightly as providers.

## Local checks run on 2026-10-14

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -p test_ci_gates.py -v
git diff --check
```

The seven contract tests passed. They include a local Trivy stub that simulates
security findings: both configured scan commands return exit 1 with the gate
flag and exit 0 when that flag is removed. The tests do not execute Maven,
SonarQube, Trivy, Docker builds, GitLab Runner, or Jenkins Pipeline; those need
isolated CI execution before claiming operational enforcement.

## Follow-up verification

1. Run GitLab CI lint and Jenkins Pipeline syntax validation in the actual CI
   installations without starting image publication.
2. Run Checkstyle against the application and resolve any existing violations.
3. Run SonarQube with a deliberately failing Quality Gate in a test project.
4. Run Trivy against an isolated known-vulnerable test image and verify the
   publish stage does not start.
5. Run a clean pipeline with protected CI credentials and review artifact sizes,
   runner permissions, and promotion permissions before enabling ECR push.

