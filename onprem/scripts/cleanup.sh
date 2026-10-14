#!/usr/bin/env bash
set -euo pipefail

ONPREM_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VAGRANT_BIN="${VAGRANT_BIN:-vagrant}"

if [[ "${CONFIRM_DESTROY:-}" != "onprem-phase1" ]]; then
  echo "Refusing to destroy VMs." >&2
  echo "Set CONFIRM_DESTROY=onprem-phase1 to delete only this Vagrant lab." >&2
  exit 1
fi

cd "${ONPREM_ROOT}"
"${VAGRANT_BIN}" destroy --force
