# Bounded outbound HTTPS exception

Status: proposed in this local change for review, 2026-11-02; expires 2026-12-02.

## Decision

Keep NAT-based public TCP/443 for AWS APIs and external addon/image registries.
Disable the module's default all-port public egress. Retain private node traffic,
control-plane HTTPS and PostgreSQL to private subnets. The path-scoped, expiring
Trivy AWS-0104 exception remains an unapproved proposal for comparison; normal
CI does not apply it.

## Why

The real scanner reports even port-bounded public egress. Removing all outbound
HTTPS would break addon image pulls and AWS service access unless images are
mirrored and VPC endpoints/proxy routing are designed and validated. Adding that
unreviewed infrastructure would increase cost/scope and risk breaking this repo.
This exception does not suppress dependency CVEs, secrets, or unrelated findings.

## Compensating checks and limits

`check-egress-policy.py` parses the actual module input HCL, requires the pinned
module/default-egress-off setting, and rejects public all-port/other-port/IPv6 or
extra public rules. Negative tests mutate each of those boundaries. The primary
CI scan invokes the guard, then scans without an ignore file. This is
configuration evidence, not runtime egress enforcement evidence.

Review it before merge and before expiry. The primary gate already blocks
release because it does not load the proposal. Expiry is a scanner exception
deadline, not AWS rule revocation or infrastructure cleanup.
A future vendor/module change also fails the guard until reviewed. Closure needs
image mirroring, endpoint/proxy design, private DNS/SG review, real traffic tests,
then removal of both the public rule and the exception (updating the guard).

## Validation-pass review: unapproved publication blocker

The production-shaped rule remains broader than the named services need:
**destination `0.0.0.0/0`, TCP/443**, applying to all traffic using the managed
worker-node SG, not just the application. It permits HTTPS to arbitrary IPv4
addresses; SGs do not inspect TLS hostnames. The source guard limits protocol/
ports and other public rules, not destination identity. No AWS traffic evidence
or CNI enforcement evidence currently establishes a narrower runtime boundary.

The normal `scan-source.sh` gate no longer loads this proposal automatically.
Unfiltered AWS-0104 findings block publication/release. The explicit
`--include-proposed-egress-exception` flag exists only to compare other findings;
a filtered zero is not an approval or a clean publication result.

### Intended destinations versus actual enforcement

| Intended path in us-east-1 | Needed by | Actual enforcement |
|---|---|---|
| Account ECR `*.dkr.ecr.us-east-1.amazonaws.com`, ECR API and S3-backed image layers | Worker image pulls | TCP/443 to any IPv4, not domain restricted |
| Regional STS, EC2, ELBv2 and Secrets Manager APIs; optional ACM/IAM/Shield/WAF APIs used by selected controllers | IRSA/controllers/ESO | Same broad rule; exact used calls need runtime inventory |
| `quay.io`, Docker Hub registry/auth/CDN endpoints and `registry.k8s.io` redirect destinations | Existing pinned monitoring/system images | CDN/redirect IPs vary; no static allowlist has been validated |
| Configured canonical Git host and Helm repository hosts | Argo source retrieval | Same node SG; app pod isolation does not establish Argo egress restrictions |

Private EKS API HTTPS and PostgreSQL/5432 have separate rules and are not part of
this exception. No database call requires arbitrary public HTTPS. Node hosts and
other pods sharing the SG can also use the public rule, so data exfiltration over
443 remains a residual risk. Expiry is **2026-12-02**, with no automatic renewal.
The owner must review before public release; no security-owner approval is claimed.

### Removal procedure

1. Inventory the actual image registry redirects, Git/Helm source hosts and AWS
   API calls in an authorized staging environment. Retain sanitized flow evidence.
2. Mirror required third-party images into the account ECR repository and update
   their reviewed Helm values. Document source image digests/provenance.
3. Plan private ECR API/DKR, STS, Secrets Manager and other necessary interface
   endpoints plus S3 gateway routing. Restrict endpoint SG/worker SG paths to the
   required identities/ports. Compare endpoint/proxy costs before provisioning.
4. Define an enforceable path for remaining Git/Helm HTTPS retrieval, such as an
   approved destination-filtering proxy. A hostname list in this document alone
   does not enforce anything. Do not add expensive network services for this lab.
5. Remove `egress_https` public CIDR and this exception; update the source guard
   to assert the reviewed private/proxy paths instead of permitting public 443.
6. Run the unfiltered scanner and real positive/negative egress probes; confirm
   image pulls, Argo retrieval and controllers still function and unrelated
   public destinations are blocked. Keep the gate failing until these checks pass.

No CIDR was guessed from transient DNS responses during local-only validation.
That would be untested infrastructure behavior and would likely break CDN pulls.

## 2026-11-04 pre-deployment assessment

[The current review](../aws-predeployment-review.md#4-aws-0104-all-three-findings-traced)
traces each environment finding to `egress_https` at `terraform/modules/eks/main.tf:43–50`
and the pinned vendor rule's CIDR lookup at line 247. All three are true positives.
Arbitrary public IPv4 access is not shown to be necessary; this proposal is not
approved. Prefer replacing actual AWS/registry/source paths and deleting the
public rule and proposal. TCP/443 does not enforce TLS, inspect hostnames, or
limit recipient identity.

The 2026-12-02 date was simply 30 days after the proposal, not an operational AWS
deadline. Expiration changes neither SG enforcement nor billing. The review
compares SG references, S3 prefix lists, private service endpoints and remaining
Git/Helm dependencies, including endpoint cost and closure/validation steps.
