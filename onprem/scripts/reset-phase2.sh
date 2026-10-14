#!/usr/bin/env bash
set -euo pipefail

ONPREM_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [[ "${CONFIRM_RESET:-}" != "onprem-phase2" ]]; then
  echo "Refusing to reset Kubernetes state." >&2
  echo "Set CONFIRM_RESET=onprem-phase2 to run kubeadm reset on the six lab nodes." >&2
  exit 1
fi

cd "${ONPREM_ROOT}/ansible"
ansible-playbook playbooks/90-reset-cluster.yml

echo "Kubeadm/CNI state was removed. VMs, containerd, packages, HAProxy, and Keepalived remain installed."

