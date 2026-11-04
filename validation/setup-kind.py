#!/usr/bin/env python3
"""Configure only the explicitly named local kind fixture; no default context."""
import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[1]
out = root / 'reports/validation-pass'
values = dict(line.split('=', 1) for line in (out / 'compose.env').read_text().splitlines())
k = ['kubectl', '--kubeconfig', str(out / 'kubeconfig'), '--request-timeout=15s']


def run(*args, data=None):
    return subprocess.check_output(k + list(args), input=data, text=True, stderr=subprocess.PIPE)


context = json.loads(run('config', 'view', '--minify', '-o', 'json'))
assert context['clusters'][0]['name'] == 'kind-platform-validation'
namespace = {'apiVersion': 'v1', 'kind': 'Namespace', 'metadata': {'name': 'platform-validation', 'labels': {'pod-security.kubernetes.io/enforce': 'restricted'}}}
run('apply', '-f', '-', data=json.dumps(namespace))
for name, secret in (
    ('platform-database', {'username': 'platform_app', 'password': values['LOCAL_DB_PASSWORD']}),
    ('platform-api-token', {'token': values['APP_API_TOKEN']}),
    ('validation-admin', {'admin-password': values['LOCAL_ADMIN_PASSWORD']}),
):
    run('apply', '-f', '-', data=json.dumps({'apiVersion': 'v1', 'kind': 'Secret', 'metadata': {'name': name, 'namespace': 'platform-validation'}, 'type': 'Opaque', 'stringData': secret}))
cm = {'apiVersion': 'v1', 'kind': 'ConfigMap', 'metadata': {'name': 'validation-db-bootstrap', 'namespace': 'platform-validation'}, 'data': {'bootstrap.sql': (root / 'scripts/database/bootstrap.sql').read_text(), 'init-db.sh': (root / 'validation/compose/init-db.sh').read_text()}}
run('apply', '-f', '-', data=json.dumps(cm))
run('apply', '-f', str(root / 'validation/kind/postgres.yaml'))
run('-n', 'platform-validation', 'rollout', 'status', 'deployment/validation-postgres', '--timeout=180s')
rendered = subprocess.check_output(['helm', 'template', 'platform-app', str(root / 'helm/platform-app'), '-f', str(root / 'validation/kind/values.yaml')], text=True)
run('apply', '-f', '-', data=rendered)
run('-n', 'platform-validation', 'rollout', 'status', 'deployment/platform-app', '--timeout=180s')
edge = {'apiVersion': 'v1', 'kind': 'ConfigMap', 'metadata': {'name': 'validation-edge', 'namespace': 'platform-validation'}, 'data': {'nginx.conf': (root / 'validation/kind/nginx.conf').read_text()}}
run('apply', '-f', '-', data=json.dumps(edge))
run('apply', '-f', str(root / 'validation/kind/edge.yaml'))
run('-n', 'platform-validation', 'rollout', 'status', 'deployment/validation-edge', '--timeout=120s')
print('Prepared the named kind test fixture; credentials were not printed')
