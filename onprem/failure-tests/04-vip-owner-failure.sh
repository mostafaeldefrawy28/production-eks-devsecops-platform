#!/usr/bin/env bash
set -euo pipefail

FAILURE_TEST_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec "${FAILURE_TEST_DIR}/../scripts/test-vip-failover.sh" "$@"

