#!/usr/bin/env bash
# Reproducible Linux amd64 tools. Download archives are verified before extraction.
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
: "${1:?Usage: install-ci-tools.sh ABSOLUTE_DESTINATION}"
case "$1" in /*) ;; *) echo 'Destination must be absolute' >&2; exit 2 ;; esac
python3 - "$root/tools/ci-downloads.lock" "$1" <<'PY'
import hashlib
from pathlib import Path
import sys
import tarfile
import tempfile
import urllib.request

lock, destination = Path(sys.argv[1]), Path(sys.argv[2])
destination.mkdir(parents=True, exist_ok=True)
for line in lock.read_text().splitlines():
    name, digest, url = line.split()
    with tempfile.TemporaryDirectory(prefix='platform-tool-') as directory:
        archive = Path(directory) / 'tool.tar.gz'
        urllib.request.urlretrieve(url, archive)
        if hashlib.sha256(archive.read_bytes()).hexdigest() != digest:
            raise SystemExit(f'Checksum mismatch: {name}')
        with tarfile.open(archive) as tar:
            members = [m for m in tar.getmembers() if m.isfile() and m.name.split('/')[-1] == name]
            if len(members) != 1:
                raise SystemExit(f'Expected exactly one binary: {name}')
            target = destination / name
            target.write_bytes(tar.extractfile(members[0]).read())
            target.chmod(0o755)
    print(f'Installed checksum-verified {name}')
PY
