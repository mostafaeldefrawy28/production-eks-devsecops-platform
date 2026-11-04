# Reviewed GitOps with Argo CD

Status: implemented in source, 2026-11-02; cloud runtime validation remains separate.

## Decision

Publish a verified image and propose an image-values PR. Argo reconciles after review. Preserve alternative CI paths with one promotion owner per environment.

## Why

Separates artifact creation from deployment authorization; provides auditable desired state and durable Git rollback without cluster credentials in publishing CI.

## Trade-offs

Git/Argo become delivery dependencies; self heal overrides emergency changes. Built-in-token PRs do not trigger normal Actions events. Branch/environment controls must be configured outside YAML.
