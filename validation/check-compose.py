#!/usr/bin/env python3
"""Actual Compose integration/failure checks. No AWS or external notifications."""
import base64
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports/validation-pass'
SECRETS = dict(line.split('=', 1) for line in (OUT / 'compose.env').read_text().splitlines())
COMPOSE = ['docker', 'compose', '--env-file', str(OUT / 'compose.env'), '-f', str(ROOT / 'docker-compose.validation.yml')]
RESULT = {'started_at': datetime.now(timezone.utc).isoformat(), 'scope': 'Disposable local Compose; not AWS/ALB/GitOps', 'checks': {}}


def request(port, path, method='GET', body=None, auth=None):
    headers = {}
    if auth:
        headers['Authorization'] = auth
    if body is not None:
        headers['Content-Type'] = 'application/json'
        body = json.dumps(body).encode()
    req = urllib.request.Request(f'http://127.0.0.1:{port}{path}', data=body, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as response:
            return response.status, response.read().decode()
    except urllib.error.HTTPError as response:
        return response.code, response.read().decode()


def wait_for(check, timeout=90):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            value = check()
            if value:
                return value
        except (OSError, ValueError):
            pass
        time.sleep(1)
    raise AssertionError('Timed out waiting for runtime condition')


def compose(*args):
    return subprocess.check_output(COMPOSE + list(args), text=True, stderr=subprocess.STDOUT)


def sql(query):
    return compose('exec', '-T', 'postgres', 'psql', '-U', 'platform_admin_tests', '-d', 'platform', '-At', '-v', 'ON_ERROR_STOP=1', '-c', query).strip()


def app_state():
    container = compose('ps', '-q', 'app').strip()
    return subprocess.check_output(['docker', 'inspect', '-f', '{{.State.StartedAt}} {{.RestartCount}}', container], text=True).strip()


def token():
    return 'Bearer ' + SECRETS['APP_API_TOKEN']


def items():
    status, body = request(18082, '/api/work-items?limit=100', auth=token())
    assert status == 200
    return json.loads(body)


try:
    wait_for(lambda: request(18082, '/actuator/health/readiness')[0] == 200)
    assert (OUT / 'empty-database.log').read_text().strip().splitlines() == ['0', 'f|f|f']
    assert sql('SELECT version FROM platform.flyway_schema_history WHERE success;') == '1'
    assert sql("SELECT count(*) FROM platform.work_item;") == '0', 'Start from a fresh validation volume'
    RESULT['checks']['empty_database_migration'] = {'tables_before_app': 0, 'successful_versions': ['1'], 'application_role_superuser_createdb_createrole': [False, False, False]}
    assert request(18082, '/api/work-items')[0] == 401
    for i in range(20):
        status, _ = request(18082, '/api/work-items', 'POST', {'title': f'Validation customer workflow {i}'}, token())
        assert status == 201
    before = items()
    assert len(before) == 20
    assert request(18083, '/api/status')[0] == 200
    assert request(18083, '/actuator/prometheus')[0] == 404
    RESULT['checks']['api'] = {'seeded_items': 20, 'unauthorized': 401, 'edge_status': 200, 'public_actuator': 404}

    query = urllib.parse.urlencode({'query': 'up{job="platform-app"}'})
    wait_for(lambda: any(x['value'][1] == '1' for x in json.loads(request(19090, '/api/v1/query?' + query)[1])['data']['result']))
    histogram = json.loads(request(19090, '/api/v1/query?' + urllib.parse.urlencode({'query': 'http_server_requests_seconds_bucket{application="platform-app"}'}))[1])['data']['result']
    assert histogram
    RESULT['checks']['metrics'] = {'scrape_up': 1, 'http_histogram_series': len(histogram)}
    grafana_auth = 'Basic ' + base64.b64encode(('validation:' + SECRETS['GRAFANA_PASSWORD']).encode()).decode()
    uid = json.loads((ROOT / 'monitoring/grafana/platform-app-dashboard.json').read_text())['uid']
    wait_for(lambda: request(13000, '/api/health')[0] == 200)
    assert request(13000, '/api/dashboards/uid/' + uid, auth=grafana_auth)[0] == 200
    datasources = json.loads(request(13000, '/api/datasources', auth=grafana_auth)[1])
    assert {d['uid'] for d in datasources} == {'prometheus', 'loki'}
    RESULT['checks']['grafana'] = {'dashboard_uid': uid, 'provisioned_datasources': ['prometheus', 'loki']}
    log_query = '/loki/api/v1/query_range?' + urllib.parse.urlencode({'query': '{namespace="compose-validation",app="app"}', 'limit': 5})
    logs = wait_for(lambda: json.loads(request(13100, log_query)[1])['data']['result'])
    RESULT['checks']['logs'] = {'collector': 'Alloy Docker API', 'loki_streams': len(logs), 'sample_lines': sum(len(stream['values']) for stream in logs)}
    print('PASS: fresh migration, restricted DB user, API, histogram, Grafana and real Loki logs', flush=True)

    state = app_state()
    start = time.monotonic()
    try:
        compose('stop', '-t', '2', 'postgres')
        wait_for(lambda: request(18082, '/actuator/health/readiness')[0] == 503)
        assert request(18082, '/actuator/health/liveness')[0] == 200
        assert request(18082, '/api/work-items', auth=token())[0] == 503
        assert request(18083, '/api/work-items', auth=token())[0] == 503
    finally:
        compose('start', 'postgres')
    wait_for(lambda: request(18082, '/actuator/health/readiness')[0] == 200)
    assert items() == before
    assert app_state() == state
    RESULT['checks']['database_outage'] = {'readiness_during': 503, 'liveness_during': 200, 'edge_data_api_during': 503, 'recovered': 200, 'same_app_start_time_and_restart_count': True, 'persisted_records': 20, 'experiment_seconds': round(time.monotonic() - start, 2)}
    print('PASS: real container DB outage recovered with no application restart and all records intact', flush=True)

    try:
        compose('stop', '-t', '2', 'app')
        wait_for(lambda: request(18083, '/api/status')[0] == 502)
        alerts = wait_for(lambda: [a for a in json.loads(request(19093, '/api/v2/alerts')[1]) if a['labels'].get('alertname') == 'ValidationAppUnavailable'], timeout=60)
        RESULT['checks']['application_outage'] = {'edge_status': 502, 'prometheus_alert_received_by_alertmanager': True, 'external_notification_sent': False}
    finally:
        compose('start', 'app')
    wait_for(lambda: request(18082, '/actuator/health/readiness')[0] == 200)
    assert request(18083, '/api/status')[0] == 200
    assert items() == before
    assert sql('SELECT count(*) FROM platform.flyway_schema_history WHERE success;') == '1'
    RESULT['checks']['application_outage']['recovered'] = 200
    RESULT['checks']['application_outage']['migration_not_reapplied'] = True
    print('PASS: edge 502, real Prometheus-to-Alertmanager alert, restart and migration idempotency', flush=True)
    RESULT['status'] = 'passed'
except Exception as error:
    RESULT['status'] = 'failed'
    RESULT['error'] = f'{type(error).__name__}: {error}'
    raise
finally:
    RESULT['finished_at'] = datetime.now(timezone.utc).isoformat()
    (OUT / 'compose-results.json').write_text(json.dumps(RESULT, indent=2) + '\n')
