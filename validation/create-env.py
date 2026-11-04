#!/usr/bin/env python3
"""Generate disposable credentials in an ignored, owner-readable file only."""
import os
from pathlib import Path
import secrets

out = Path(__file__).resolve().parents[1] / 'reports/validation-pass/compose.env'
out.parent.mkdir(parents=True, exist_ok=True)
# Preserve credentials while fixtures are running; never print them.
if not out.exists():
    content = '\n'.join(k + '=' + secrets.token_hex(32) for k in (
        'LOCAL_ADMIN_PASSWORD', 'LOCAL_DB_PASSWORD', 'APP_API_TOKEN', 'GRAFANA_PASSWORD'))
    content += f'\nDOCKER_GID={os.stat("/var/run/docker.sock").st_gid}\n'
    descriptor = os.open(out, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, 'w') as stream:
        stream.write(content)
    print('Created ignored, mode-0600 fixture credentials')
else:
    print('Kept existing fixture credentials')
