#!/usr/bin/env python3
"""Bounded faults on the named disposable kind cluster only. Never use default context."""
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import threading
import time
import urllib.request
import urllib.error

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports/validation-pass'
K = ['kubectl', '--kubeconfig', str(OUT / 'kubeconfig'), '--request-timeout=15s', '-n', 'platform-validation']
SECRETS = dict(line.split('=', 1) for line in (OUT / 'compose.env').read_text().splitlines())
RESULT = {'started_at': datetime.now(timezone.utc).isoformat(), 'scope': 'kind v1.36.4, local chart/NGINX/PVC, no Argo/ALB/AWS/CNI/HPA validation', 'checks': {}}


def kubectl(*args):
    return subprocess.check_output(K + list(args), text=True, stderr=subprocess.PIPE)


def pods():
    return json.loads(kubectl('get', 'pods', '-l', 'app.kubernetes.io/name=platform-app', '-o', 'json'))['items']


def ready(pod):
    return not pod['metadata'].get('deletionTimestamp') and any(c['type'] == 'Ready' and c['status'] == 'True' for c in pod['status'].get('conditions', []))


def wait_for(check, timeout=120):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            value = check()
            if value:
                return value
        except (OSError, ValueError, subprocess.SubprocessError):
            pass
        time.sleep(1)
    raise AssertionError('Timed out waiting for kind runtime condition')


def http(path='/api/status', method='GET', body=None):
    headers = {'Authorization': 'Bearer ' + SECRETS['APP_API_TOKEN']}
    data = json.dumps(body).encode() if body else None
    if body:
        headers['Content-Type'] = 'application/json'
    req = urllib.request.Request('http://127.0.0.1:18084' + path, headers=headers, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=40 if method == 'POST' else 8) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as r:
        return r.code, r.read().decode()


def rollout():
    return kubectl('rollout', 'status', 'deployment/platform-app', '--timeout=150s')


def cpu_stat(name):
    return dict((k, int(v)) for k, v in (line.split() for line in kubectl('exec', name, '--', 'cat', '/sys/fs/cgroup/cpu.stat').splitlines()))


try:
    assert json.loads(subprocess.check_output(K[:4] + ['config', 'view', '--minify', '-o', 'json'], text=True))['clusters'][0]['name'] == 'kind-platform-validation'
    rollout()
    wait_for(lambda: http()[0] == 200)
    for i in range(5):
        assert http('/api/work-items', 'POST', {'title': f'kind recovery record {i}'})[0] == 201
    original = json.loads(http('/api/work-items?limit=100')[1])
    assert len(original) == 5
    RESULT['checks']['initial'] = {'ready_replicas': len([p for p in pods() if ready(p)]), 'persisted_records': 5}

    pod = next(p for p in pods() if ready(p))
    name, uid = pod['metadata']['name'], pod['metadata']['uid']
    count = pod['status']['containerStatuses'][0]['restartCount']
    container = pod['status']['containerStatuses'][0]['containerID'].split('://', 1)[1]
    statuses = []
    stop = threading.Event()

    def observe():
        while not stop.is_set():
            try:
                statuses.append(http()[0])
            except OSError:
                statuses.append('network-error')
            stop.wait(0.1)

    thread = threading.Thread(target=observe)
    thread.start()
    try:
        subprocess.run(['docker', 'exec', 'platform-validation-control-plane', 'ctr', '--namespace=k8s.io', 'tasks', 'kill', '--signal', 'SIGKILL', container], check=True, capture_output=True)
        recovered = wait_for(lambda: next((p for p in pods() if p['metadata']['uid'] == uid and ready(p) and p['status']['containerStatuses'][0]['restartCount'] > count), None))
    finally:
        stop.set()
        thread.join()
    last = recovered['status']['containerStatuses'][0]['lastState']['terminated']
    RESULT['checks']['pod_crash'] = {'signal': 'SIGKILL', 'exit_code': last['exitCode'], 'same_pod_uid': True, 'restart_count_before': count, 'restart_count_after': recovered['status']['containerStatuses'][0]['restartCount'], 'observed_http_requests': len(statuses), 'non_200_during_crash': sum(s != 200 for s in statuses), 'recovered': http()[0]}
    print('PASS: actual SIGKILL, kubelet restarted the container, readiness/API recovered', flush=True)

    try:
        kubectl('patch', 'deployment/platform-app', '--type=strategic', '-p', json.dumps({'spec': {'template': {'spec': {'containers': [{'name': 'platform-app', 'readinessProbe': {'httpGet': {'path': '/deliberately-invalid-readiness'}}}]}}}}))
        unready = wait_for(lambda: [p for p in pods() if p['spec']['containers'][0]['readinessProbe']['httpGet']['path'] == '/deliberately-invalid-readiness' and not ready(p) and any(c.get('state', {}).get('running') for c in p['status'].get('containerStatuses', []))])
        events = wait_for(lambda: [e for e in json.loads(kubectl('get', 'events', '-o', 'json'))['items'] if 'Readiness probe failed' in e.get('message', '') and e.get('involvedObject', {}).get('name') in {p['metadata']['name'] for p in unready}])
        RESULT['checks']['bad_readiness'] = {'probe_failure_event_seen': True, 'new_unready_pods': len(unready), 'old_ready_pods': len([p for p in pods() if ready(p)]), 'edge_status': http()[0], 'rollout_completed': False}
        assert RESULT['checks']['bad_readiness']['old_ready_pods'] >= 1 and http()[0] == 200
    finally:
        kubectl('rollout', 'undo', 'deployment/platform-app')
        rollout()
    print('PASS: bad readiness rejected new pod; existing replica kept serving; rollback recovered', flush=True)

    try:
        kubectl('set', 'image', 'deployment/platform-app', 'platform-app=platform-app:does-not-exist-validation')
        bad = wait_for(lambda: [p for p in pods() if any(c.get('state', {}).get('waiting', {}).get('reason') == 'ErrImageNeverPull' for c in p['status'].get('containerStatuses', []))])
        assert http()[0] == 200
        RESULT['checks']['bad_image'] = {'observed_reason': 'ErrImageNeverPull', 'image_pull_policy': 'Never (preloaded local image fixture)', 'edge_status': 200, 'new_bad_pods': len(bad), 'rollout_completed': False}
    finally:
        kubectl('rollout', 'undo', 'deployment/platform-app')
        rollout()
    print('PASS: nonexistent image blocked; old replicas served; rollback recovered', flush=True)

    pod = next(p for p in pods() if ready(p))['metadata']['name']
    maximum = kubectl('exec', pod, '--', 'cat', '/sys/fs/cgroup/cpu.max').strip()
    assert maximum.split()[0] != 'max', 'Fault must be CPU bounded'
    before = cpu_stat(pod)
    start = time.monotonic()
    kubectl('exec', pod, '--', 'sh', '-c', 'a=""; b=""; trap \'kill "$a" "$b" 2>/dev/null || true\' EXIT; yes >/dev/null & a=$!; yes >/dev/null & b=$!; sleep 15')
    elapsed = time.monotonic() - start
    after = cpu_stat(pod)
    used = (after['usage_usec'] - before['usage_usec']) / 1_000_000 / elapsed
    assert used > 0.25 and after['nr_throttled'] > before['nr_throttled']
    RESULT['checks']['high_cpu'] = {'duration_seconds': round(elapsed, 2), 'cpu_max': maximum, 'measured_cpu_cores': round(used, 3), 'throttled_periods_increase': after['nr_throttled'] - before['nr_throttled'], 'edge_after': http()[0], 'hpa_tested': False}
    print('PASS: bounded high-CPU load measured from container cgroup with actual throttling', flush=True)

    try:
        kubectl('scale', 'deployment/platform-app', '--replicas=0')
        wait_for(lambda: http()[0] == 502)
        RESULT['checks']['no_backends'] = {'edge_status': 502, 'proxy': 'local NGINX, not AWS ALB'}
    finally:
        kubectl('scale', 'deployment/platform-app', '--replicas=2')
        rollout()
    assert json.loads(http('/api/work-items?limit=100')[1]) == original
    RESULT['checks']['no_backends']['recovered'] = http()[0]
    RESULT['status'] = 'passed'
except Exception as error:
    RESULT['status'] = 'failed'
    RESULT['error'] = f'{type(error).__name__}: {error}'
    raise
finally:
    RESULT['finished_at'] = datetime.now(timezone.utc).isoformat()
    (OUT / 'kind-results.json').write_text(json.dumps(RESULT, indent=2) + '\n')
