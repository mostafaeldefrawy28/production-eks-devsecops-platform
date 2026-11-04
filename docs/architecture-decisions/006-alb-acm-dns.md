# ALB/ACM with explicit DNS ownership

Status: implemented in source, 2026-11-02; cloud runtime validation remains separate.

## Decision

Disable ingress until an owned hostname and validated ACM ARN exist. Use the optional Terraform certificate/DNS root and bind the Route 53 alias after ALB creation.

## Why

Avoids fake deployable TLS defaults. ALB/ACM matches the AWS design; Terraform is enough for one owned DNS record.

## Trade-offs

Bootstrap has two stages. ExternalDNS is deferred; adopting it requires record ownership transfer, zone-scoped IRSA and unique TXT ownership. TLS terminates at ALB; workload mTLS is not configured.
