#!/usr/bin/env bash
set -euo pipefail

ONPREM_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VIP="192.168.57.10"
ORIGINAL_OWNER=""

if [[ "${CONFIRM_FAILOVER_TEST:-}" != "onprem-vip" ]]; then
  echo "Refusing to stop Keepalived." >&2
  echo "Set CONFIRM_FAILOVER_TEST=onprem-vip to run the reversible VIP failure test." >&2
  exit 1
fi

cd "${ONPREM_ROOT}/ansible"

find_vip_owner() {
  local host
  for host in cp1 cp2 cp3; do
    if ansible "${host}" -m shell -a "ip -4 address show | grep -Fqw ${VIP}" --one-line >/dev/null 2>&1; then
      echo "${host}"
      return 0
    fi
  done
  return 1
}

recover_original_owner() {
  if [[ -n "${ORIGINAL_OWNER}" ]]; then
    ansible "${ORIGINAL_OWNER}" --become -m systemd -a "name=keepalived state=started" >/dev/null || true
  fi
}
trap recover_original_owner EXIT

ORIGINAL_OWNER="$(find_vip_owner)"
echo "Original VIP owner: ${ORIGINAL_OWNER}"

ansible cp1 --become -m command \
  -a "kubectl --kubeconfig /etc/kubernetes/admin.conf get --raw=/readyz" >/dev/null

ansible "${ORIGINAL_OWNER}" --become -m systemd \
  -a "name=keepalived state=stopped" >/dev/null

SECONDS=0
NEW_OWNER=""
while ((SECONDS < 30)); do
  NEW_OWNER="$(find_vip_owner || true)"
  if [[ -n "${NEW_OWNER}" ]] && [[ "${NEW_OWNER}" != "${ORIGINAL_OWNER}" ]]; then
    break
  fi
  sleep 1
done

if [[ -z "${NEW_OWNER}" ]] || [[ "${NEW_OWNER}" == "${ORIGINAL_OWNER}" ]]; then
  echo "VIP did not move within 30 seconds." >&2
  exit 1
fi

ansible cp1 --become -m command \
  -a "kubectl --kubeconfig /etc/kubernetes/admin.conf get --raw=/readyz" >/dev/null

echo "VIP moved ${ORIGINAL_OWNER} -> ${NEW_OWNER} in ${SECONDS}s; API remained reachable."
