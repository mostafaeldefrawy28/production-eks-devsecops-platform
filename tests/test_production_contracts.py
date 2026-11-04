"""Executable negative checks for the new release, secret, and traffic boundaries."""
import importlib.util
from pathlib import Path
import subprocess
import tempfile
import unittest
import yaml

ROOT = Path(__file__).resolve().parents[1]


def render(*options):
    return subprocess.run(['helm', 'template', 'platform-app', 'helm/platform-app',
                           '-f', 'gitops/environments/prod/app-values.yaml', *options],
                          cwd=ROOT, text=True, capture_output=True)


class ChartBoundaryTests(unittest.TestCase):
    def test_default_chart_has_no_placeholder_ingress_or_generated_secret(self):
        result = render()
        self.assertEqual(result.returncode, 0, result.stderr)
        docs = [doc for doc in yaml.safe_load_all(result.stdout) if doc]
        self.assertFalse(any(doc['kind'] in ('Ingress', 'Secret', 'Role') for doc in docs))
        deployment = next(doc for doc in docs if doc['kind'] == 'Deployment')
        pod = deployment['spec']['template']['spec']
        self.assertFalse(pod['automountServiceAccountToken'])
        self.assertIn('startupProbe', pod['containers'][0])
        self.assertFalse(any(env['name'] == 'APP_DEMO_SECRET' for env in pod['containers'][0]['env']))

    def test_alb_and_db_fail_closed_without_real_inputs(self):
        for args in (
            ('--set', 'ingress.enabled=true'),
            ('--set', 'database.enabled=true'),
            ('--set', 'database.enabled=true', '--set-string', 'database.url=jdbc:postgresql://db/platform',
             '--set', 'networkPolicy.enabled=true'),
        ):
            self.assertNotEqual(render(*args).returncode, 0, args)

    def test_database_secrets_and_policy_are_connected(self):
        result = render('--set', 'database.enabled=true', '--set-string', 'database.url=jdbc:postgresql://db/platform',
                        '--set', 'database.externalSecret.enabled=true',
                        '--set-string', 'database.externalSecret.region=us-east-1',
                        '--set-string', 'database.externalSecret.roleArn=arn:aws:iam::123456789012:role/app-secret',
                        '--set-string', 'database.externalSecret.secretArn=arn:aws:secretsmanager:us-east-1:123456789012:secret:app',
                        '--set', 'networkPolicy.enabled=true',
                        '--set-string', 'networkPolicy.databaseCidrs[0]=10.30.0.0/16')
        self.assertEqual(result.returncode, 0, result.stderr)
        docs = [d for d in yaml.safe_load_all(result.stdout) if d]
        targets = {d['spec']['target']['name'] for d in docs if d['kind'] == 'ExternalSecret'}
        deployment = next(d for d in docs if d['kind'] == 'Deployment')
        env = deployment['spec']['template']['spec']['containers'][0]['env']
        refs = {e['valueFrom']['secretKeyRef']['name'] for e in env if 'secretKeyRef' in e.get('valueFrom', {})}
        self.assertEqual(targets, refs)
        policy = next(d for d in docs if d['kind'] == 'NetworkPolicy')
        ports = {p['port'] for rule in policy['spec']['egress'] for p in rule['ports']}
        self.assertEqual(ports, {53, 5432})
        self.assertNotIn('password:', result.stdout)

    def test_alb_blocks_public_actuator_without_blocking_health_check(self):
        result = render('--set', 'ingress.enabled=true', '--set-string', 'ingress.hostname=work.internal.test',
                        '--set-string', 'ingress.certificateArn=arn:aws:acm:us-east-1:123456789012:certificate/1234-abcd')
        self.assertEqual(result.returncode, 0, result.stderr)
        ingress = next(d for d in yaml.safe_load_all(result.stdout) if d and d['kind'] == 'Ingress')
        self.assertNotIn('tls', ingress['spec'])
        first = ingress['spec']['rules'][0]['http']['paths'][0]
        self.assertEqual(first['path'], '/actuator')
        self.assertEqual(first['backend']['service']['port']['name'], 'use-annotation')
        self.assertEqual(ingress['metadata']['annotations']['alb.ingress.kubernetes.io/healthcheck-path'],
                         '/actuator/health/readiness')


class GitHubReleaseBoundaryTests(unittest.TestCase):
    def test_aws_credentials_only_follow_all_gates(self):
        release = yaml.load((ROOT / '.github/workflows/release.yml').read_text(), Loader=yaml.BaseLoader)
        self.assertEqual(release['jobs']['gates']['needs'], 'guard')
        self.assertEqual(release['jobs']['publish']['needs'], 'gates')
        self.assertEqual(release['jobs']['gates']['with']['require_sonar'], 'true')
        self.assertEqual(release['jobs']['guard']['if'], "github.ref == 'refs/heads/main'")
        self.assertEqual(release['jobs']['publish']['environment'], '${{ inputs.environment }}')
        ci = yaml.load((ROOT / '.github/workflows/ci.yml').read_text(), Loader=yaml.BaseLoader)
        self.assertEqual(ci['permissions'], {'contents': 'read'})
        self.assertNotIn('id-token', str(ci))
        steps = ci['jobs']['validate']['steps']
        build = next(s['run'] for s in steps if s.get('name') == 'Build and scan the image before publication')
        self.assertLess(build.index('trivy image --exit-code 1'), build.index('docker save'))
        self.assertNotIn('docker push', str(ci))
        self.assertNotIn('kubectl apply', str(release))
        for workflow in (ci, release):
            for job in workflow['jobs'].values():
                for step in job.get('steps', []):
                    if 'uses' in step:
                        self.assertRegex(step['uses'], r'@[a-f0-9]{40}$')

    def test_promotion_updates_only_image_mapping_and_rejects_injection(self):
        spec = importlib.util.spec_from_file_location('promotion', ROOT / 'scripts/update-gitops-image.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'values.yaml'
            original = 'image:\n  repository: old\n  tag: old\n\nother:\n  tag: keep\n'
            path.write_text(original)
            module.update(path, 'registry.invalid/team/app', 'sha-123')
            self.assertEqual(yaml.safe_load(path.read_text())['other']['tag'], 'keep')
            for tag in ('$(id)', 'bad\nother: injected', '; rm -rf /'):
                with self.assertRaises(ValueError):
                    module.update(path, 'registry.invalid/team/app', tag)

    def test_missing_promotion_credentials_fail_before_mutating_git(self):
        result = subprocess.run(['env', '-u', 'GH_TOKEN', 'bash', 'scripts/propose-gitops-promotion.sh'],
                                cwd=ROOT, text=True, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Missing GitHub token', result.stderr)


class EgressExceptionTests(unittest.TestCase):
    def test_public_egress_cannot_expand_under_exception(self):
        import copy
        spec = importlib.util.spec_from_file_location('egress', ROOT / 'scripts/check-egress-policy.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        baseline = module.configuration()
        module.check(baseline)
        for mutation in ('allports', 'newrule', 'recommended', 'ipv6'):
            changed = copy.deepcopy(baseline)
            rules = changed['node_security_group_additional_rules']
            if mutation == 'allports':
                rules['egress_https']['protocol'] = '-1'
            elif mutation == 'newrule':
                rules['extra'] = dict(rules['egress_https'])
            elif mutation == 'recommended':
                changed['node_security_group_enable_recommended_rules'] = True
            else:
                rules['egress_https']['ipv6_cidr_blocks'] = ['::/0']
            with self.assertRaises(ValueError, msg=mutation):
                module.check(changed)


class PublicationScanBoundaryTests(unittest.TestCase):
    def test_unapproved_exception_is_never_loaded_by_default(self):
        import os
        with tempfile.TemporaryDirectory() as directory:
            fake = Path(directory) / 'trivy'
            args = Path(directory) / 'arguments.txt'
            fake.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$TEST_ARGS"\n')
            fake.chmod(0o755)
            env = os.environ.copy()
            env['PATH'] = directory + os.pathsep + env['PATH']
            env['TEST_ARGS'] = str(args)
            default = subprocess.run(['bash', 'scripts/scan-source.sh'], cwd=ROOT, env=env,
                                     text=True, capture_output=True)
            self.assertEqual(default.returncode, 0, default.stderr)
            self.assertNotIn('--ignorefile', args.read_text().splitlines())
            comparison = subprocess.run(['bash', 'scripts/scan-source.sh', '--include-proposed-egress-exception'],
                                        cwd=ROOT, env=env, text=True, capture_output=True)
            self.assertEqual(comparison.returncode, 0, comparison.stderr)
            self.assertIn('--ignorefile', args.read_text().splitlines())
            self.assertIn('not a publication gate pass', comparison.stderr)
