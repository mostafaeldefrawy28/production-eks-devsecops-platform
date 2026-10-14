#!/usr/bin/env bash
set -euo pipefail

ONPREM_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VAGRANT_BIN="${VAGRANT_BIN:-vagrant}"

"${ONPREM_ROOT}/scripts/preflight.sh"

cd "${ONPREM_ROOT}"
"${VAGRANT_BIN}" validate
"${VAGRANT_BIN}" up --no-provision

cd "${ONPREM_ROOT}/ansible"
ansible-playbook playbooks/00-preflight.yml
ansible-playbook playbooks/01-os-baseline.yml
ansible-playbook playbooks/99-validate.yml

echo "Phase 1 provisioning and live validation completed."
