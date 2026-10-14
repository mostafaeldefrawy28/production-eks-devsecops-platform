# Controlled Failure Tests

Failure tests are added only when the component they exercise exists and has a proven recovery path.

Phase 2 provides `04-vip-owner-failure.sh`. It stops Keepalived on the current VIP owner, measures migration to another control plane, verifies API readiness through the VIP, and restores the original service through a shell trap.

It is opt-in and refuses to run unless `CONFIRM_FAILOVER_TEST=onprem-vip` is set. Do not run it before normal Phase 2 validation passes.

The remaining pod, worker, GitOps, application, storage, and quorum scenarios belong to later phases. Placeholder scripts are intentionally not presented as implemented tests.

