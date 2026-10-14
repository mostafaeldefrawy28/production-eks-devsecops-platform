#!/usr/bin/env bash
set -euo pipefail

ONPREM_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VAGRANT_BIN="${VAGRANT_BIN:-vagrant}"
VBOXMANAGE_BIN="${VBOXMANAGE_BIN:-VBoxManage}"
RUBY_BIN="${RUBY_BIN:-}"

if [[ -z "${RUBY_BIN}" ]]; then
  if command -v ruby >/dev/null 2>&1; then
    RUBY_BIN="$(command -v ruby)"
  elif [[ -x /opt/vagrant/embedded/bin/ruby ]]; then
    RUBY_BIN=/opt/vagrant/embedded/bin/ruby
  fi
fi

python3 "${ONPREM_ROOT}/scripts/validate_static.py"
bash -n "${ONPREM_ROOT}"/scripts/*.sh

if [[ -n "${RUBY_BIN}" ]]; then
  "${RUBY_BIN}" -c "${ONPREM_ROOT}/Vagrantfile"
else
  echo "NOT RUN: Vagrantfile Ruby syntax check requires Ruby."
fi

if command -v ansible-playbook >/dev/null 2>&1; then
  (
    cd "${ONPREM_ROOT}/ansible"
    for playbook in playbooks/*.yml; do
      ansible-playbook --syntax-check "${playbook}"
    done
  )
else
  echo "NOT RUN: Ansible syntax checks require ansible-playbook."
fi

if command -v "${VAGRANT_BIN}" >/dev/null 2>&1 && command -v "${VBOXMANAGE_BIN}" >/dev/null 2>&1; then
  (
    cd "${ONPREM_ROOT}"
    "${VAGRANT_BIN}" validate
  )
else
  echo "NOT RUN: Vagrant validation requires both Vagrant and VirtualBox."
fi

echo "On-prem Phase 1 and Phase 2 available static checks passed."
