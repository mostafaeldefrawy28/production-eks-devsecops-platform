#!/usr/bin/env bash
set -euo pipefail

ONPREM_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LAB_PROFILE="${LAB_PROFILE:-demo}"
VAGRANT_BIN="${VAGRANT_BIN:-vagrant}"
VBOXMANAGE_BIN="${VBOXMANAGE_BIN:-VBoxManage}"
PREFLIGHT_FAILURES=0
RUNNING_IN_WSL=false
WINDOWS_VAGRANT_VERSION=""

# shellcheck disable=SC1091
source "${ONPREM_ROOT}/versions.env"

fail_check() {
  echo "FAIL: $*" >&2
  PREFLIGHT_FAILURES=$((PREFLIGHT_FAILURES + 1))
}

pass_check() {
  echo "PASS: $*"
}

version_at_least() {
  local actual="$1"
  local minimum="$2"
  [[ "$(printf '%s\n%s\n' "${minimum}" "${actual}" | sort -V | head -n1)" == "${minimum}" ]]
}

require_command() {
  local command_name="$1"
  if command -v "${command_name}" >/dev/null 2>&1; then
    pass_check "${command_name} is available"
  else
    fail_check "${command_name} is required"
  fi
}

for command_name in "${VAGRANT_BIN}" "${VBOXMANAGE_BIN}" ansible ansible-playbook ansible-inventory python3; do
  require_command "${command_name}"
done

if [[ "$(uname -r)" == *microsoft* ]]; then
  RUNNING_IN_WSL=true

  if [[ "${VAGRANT_BIN}" == *.exe ]]; then
    pass_check "Windows Vagrant is selected for Windows-loopback SSH access"
  else
    if [[ "${VAGRANT_WSL_ENABLE_WINDOWS_ACCESS:-}" == "1" ]]; then
      pass_check "VAGRANT_WSL_ENABLE_WINDOWS_ACCESS=1"
    else
      fail_check "set VAGRANT_WSL_ENABLE_WINDOWS_ACCESS=1 for the Linux Vagrant WSL integration"
    fi
  fi

  if command -v vagrant.exe >/dev/null 2>&1; then
    WINDOWS_VAGRANT_VERSION="$(vagrant.exe --version 2>/dev/null | tr -d '\r' | awk '{print $2}')"
    if [[ -n "${WINDOWS_VAGRANT_VERSION}" ]]; then
      pass_check "Windows Vagrant ${WINDOWS_VAGRANT_VERSION} is accessible"
    else
      fail_check "Windows Vagrant is accessible but its version could not be read"
    fi
  else
    fail_check "install matching Vagrant on Windows and make vagrant.exe accessible from WSL"
  fi
fi

if command -v "${VAGRANT_BIN}" >/dev/null 2>&1; then
  vagrant_version="$("${VAGRANT_BIN}" --version | tr -d '\r' | awk '{print $2}')"
  if version_at_least "${vagrant_version}" "${MIN_VAGRANT_VERSION}"; then
    pass_check "Vagrant ${vagrant_version} satisfies minimum ${MIN_VAGRANT_VERSION}"
  else
    fail_check "Vagrant ${vagrant_version} is below minimum ${MIN_VAGRANT_VERSION}"
  fi

  if [[ "${RUNNING_IN_WSL}" == true ]] && [[ -n "${WINDOWS_VAGRANT_VERSION}" ]]; then
    if [[ "${vagrant_version}" == "${WINDOWS_VAGRANT_VERSION}" ]]; then
      pass_check "Windows and WSL Vagrant versions match (${vagrant_version})"
    else
      fail_check "Windows Vagrant ${WINDOWS_VAGRANT_VERSION} must match WSL Vagrant ${vagrant_version}"
    fi
  fi
fi

if command -v "${VBOXMANAGE_BIN}" >/dev/null 2>&1; then
  virtualbox_version="$("${VBOXMANAGE_BIN}" --version | sed -E 's/r.*$//')"
  virtualbox_major="${virtualbox_version%%.*}"
  if ((virtualbox_major >= MIN_VIRTUALBOX_MAJOR)); then
    pass_check "VirtualBox ${virtualbox_version} satisfies major version ${MIN_VIRTUALBOX_MAJOR}"
  else
    fail_check "VirtualBox ${virtualbox_version} is below major version ${MIN_VIRTUALBOX_MAJOR}"
  fi
fi

if command -v ansible >/dev/null 2>&1; then
  ansible_core_version="$(ansible --version | sed -nE '1s/.*core ([0-9.]+).*/\1/p')"
  if [[ -n "${ansible_core_version}" ]] && version_at_least "${ansible_core_version}" "${MIN_ANSIBLE_CORE_VERSION}"; then
    pass_check "ansible-core ${ansible_core_version} satisfies minimum ${MIN_ANSIBLE_CORE_VERSION}"
  else
    fail_check "ansible-core version could not be verified or is below ${MIN_ANSIBLE_CORE_VERSION}"
  fi
fi

read -r required_memory_mb required_disk_gb < <(
  python3 - "${ONPREM_ROOT}/config/lab.yml" "${LAB_PROFILE}" <<'PY'
import sys
import yaml

config_path, profile_name = sys.argv[1:]
with open(config_path, encoding="utf-8") as stream:
    config = yaml.safe_load(stream)

profiles = config["profiles"]
if profile_name not in profiles:
    raise SystemExit(f"Unknown LAB_PROFILE={profile_name}; choose from {', '.join(profiles)}")

profile = profiles[profile_name]
print(profile["minimum_host_memory_mb"], profile["minimum_free_disk_gb"])
PY
)

if [[ "${RUNNING_IN_WSL}" == true ]] && command -v powershell.exe >/dev/null 2>&1; then
  windows_memory_bytes="$(powershell.exe -NoProfile -Command '(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory' 2>/dev/null | tr -d '\r[:space:]' || true)"
  windows_disk_bytes="$(powershell.exe -NoProfile -Command '(Get-PSDrive -Name C).Free' 2>/dev/null | tr -d '\r[:space:]' || true)"

  if [[ "${windows_memory_bytes}" =~ ^[0-9]+$ ]]; then
    host_memory_mb="$((windows_memory_bytes / 1024 / 1024))"
  else
    fail_check "Windows physical memory could not be queried through powershell.exe"
    host_memory_mb=0
  fi

  if [[ "${windows_disk_bytes}" =~ ^[0-9]+$ ]]; then
    host_disk_gb="$((windows_disk_bytes / 1024 / 1024 / 1024))"
  else
    fail_check "Windows C: free space could not be queried through powershell.exe"
    host_disk_gb=0
  fi
else
  host_memory_mb="$(awk '/MemTotal/ {print int($2 / 1024)}' /proc/meminfo)"
  host_disk_kb="$(df -Pk "${ONPREM_ROOT}" | awk 'NR == 2 {print $4}')"
  host_disk_gb="$((host_disk_kb / 1024 / 1024))"
fi
host_cpus="$(getconf _NPROCESSORS_ONLN)"

if ((host_memory_mb >= required_memory_mb)); then
  pass_check "host memory ${host_memory_mb} MiB satisfies ${LAB_PROFILE} minimum ${required_memory_mb} MiB"
else
  fail_check "host memory ${host_memory_mb} MiB is below ${LAB_PROFILE} minimum ${required_memory_mb} MiB"
fi

if ((host_disk_gb >= required_disk_gb)); then
  pass_check "free disk ${host_disk_gb} GiB satisfies ${LAB_PROFILE} minimum ${required_disk_gb} GiB"
else
  fail_check "free disk ${host_disk_gb} GiB is below ${LAB_PROFILE} minimum ${required_disk_gb} GiB"
fi

if ((host_cpus >= 8)); then
  pass_check "host exposes ${host_cpus} CPUs"
else
  fail_check "at least 8 host CPUs are required; found ${host_cpus}"
fi

if rg --quiet '(vmx|svm)' /proc/cpuinfo; then
  pass_check "hardware virtualization flags are visible"
else
  fail_check "hardware virtualization flags are not visible"
fi

if ip -4 route show | rg --quiet '^192\.168\.57\.0/24'; then
  echo "WARN: 192.168.57.0/24 already exists; confirm it belongs to this VirtualBox lab."
fi

if ((PREFLIGHT_FAILURES > 0)); then
  echo "Phase 1 preflight failed with ${PREFLIGHT_FAILURES} issue(s)." >&2
  exit 1
fi

echo "Phase 1 preflight passed for profile ${LAB_PROFILE}."
