# EKS and reusable Terraform

Status: implemented in source, 2026-11-02; cloud runtime validation remains separate.

## Decision

Keep the existing EKS managed control plane and Terraform modules. Compose stacks in one platform module, retaining explicit state moves and separate state keys.

## Why

EKS demonstrates managed Kubernetes/network/IAM operations; Terraform makes dependencies and reviewable changes explicit while preserving working resources.

## Trade-offs

EKS/NAT/nodes cost more and need more operations than a VM or managed app service. Use local/on-prem development. State-address refactors require reviewed migration plans.
