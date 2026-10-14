#!/usr/bin/env bash
set -euo pipefail

ONPREM_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

"${ONPREM_ROOT}/scripts/validate-static.sh"
"${ONPREM_ROOT}/scripts/preflight.sh"

cd "${ONPREM_ROOT}/ansible"
ansible-playbook playbooks/00-preflight.yml
ansible-playbook playbooks/99-validate.yml
ansible-playbook playbooks/02-container-runtime.yml
ansible-playbook playbooks/03-kubernetes-packages.yml
ansible-playbook playbooks/04-api-ha.yml
ansible-playbook playbooks/20-validate-runtime.yml
ansible-playbook playbooks/05-bootstrap-first-control-plane.yml
ansible-playbook playbooks/06-join-control-planes.yml
ansible-playbook playbooks/07-join-workers.yml
ansible-playbook playbooks/21-validate-ha-cluster.yml

echo "Phase 2 HA Kubernetes bootstrap completed. Nodes remain NotReady until the Phase 3 CNI is installed."

