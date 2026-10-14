#!/usr/bin/env bash
set -euo pipefail

ONPREM_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VAGRANT_BIN="${VAGRANT_BIN:-vagrant}"

cd "${ONPREM_ROOT}"
"${VAGRANT_BIN}" status

cd "${ONPREM_ROOT}/ansible"
ansible kubernetes_nodes -m ping
ansible-playbook playbooks/20-validate-runtime.yml
ansible-playbook playbooks/21-validate-ha-cluster.yml

echo "Phase 2 live runtime, VIP ownership, API readiness, and node registration validation passed."
