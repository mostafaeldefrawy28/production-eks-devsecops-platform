#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
python3 scripts/check-egress-policy.py
mkdir -p reports
exception_args=()
case "${1:-}" in
  "") ;;
  --include-proposed-egress-exception)
    echo 'Using UNAPPROVED proposed HTTPS exception for comparison only; this is not a publication gate pass.' >&2
    exception_args=(--ignorefile security/trivy/egress-exception.yaml)
    ;;
  *) echo 'Usage: scan-source.sh [--include-proposed-egress-exception]' >&2; exit 2 ;;
esac
trivy fs --scanners vuln,secret,misconfig --exit-code 1 \
  --severity HIGH,CRITICAL --ignore-unfixed \
  "${exception_args[@]}" \
  --skip-dirs .git --skip-dirs '**/.terraform' --skip-dirs app/target \
  --skip-dirs rendered --skip-dirs reports --skip-dirs .trivycache \
  --skip-dirs onprem/.vagrant --skip-dirs onprem/artifacts \
  --skip-dirs docs/Mostafa-DevOps-EU-Workspace \
  --format json --output reports/trivy-fs.json .
