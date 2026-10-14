#!/usr/bin/env bash
set -euo pipefail

ONPREM_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VAGRANT_BIN="${VAGRANT_BIN:-vagrant}"

"${ONPREM_ROOT}/scripts/preflight.sh"

cd "${ONPREM_ROOT}"
"${VAGRANT_BIN}" validate
"${VAGRANT_BIN}" status

cd "${ONPREM_ROOT}/ansible"
ansible-inventory --graph
ansible kubernetes_nodes -m ping
ansible-playbook playbooks/99-validate.yml

echo "Phase 1 live validation passed."
