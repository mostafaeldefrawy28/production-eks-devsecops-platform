#!/usr/bin/env python3
"""Bound the temporary HTTPS-egress exception; reject broader SG rules."""
import json
from pathlib import Path
import hcl2

ROOT = Path(__file__).resolve().parents[1]


def normalize(value):
    if isinstance(value, dict):
        return {normalize(k): normalize(v) for k, v in value.items()}
    if isinstance(value, list):
        return [normalize(v) for v in value]
    if isinstance(value, str) and value.startswith('"') and value.endswith('"'):
        return json.loads(value)
    return value


def check(module):
    if module.get('source') != 'terraform-aws-modules/eks/aws' or module.get('version') != '20.37.2':
        raise ValueError('Re-review the scoped egress exception when the EKS module changes')
    if module.get('node_security_group_enable_recommended_rules') is not False:
        raise ValueError('Default unrestricted node egress must remain disabled')
    public_rules = []
    for name, rule in module['node_security_group_additional_rules'].items():
        if rule.get('type') != 'egress':
            continue
        cidrs = rule.get('cidr_blocks', [])
        ipv6 = rule.get('ipv6_cidr_blocks', [])
        if '::/0' in ipv6:
            raise ValueError('No unrestricted IPv6 egress is covered by the exception')
        if isinstance(cidrs, list) and '0.0.0.0/0' in cidrs:
            public_rules.append(name)
            if rule.get('protocol') != 'tcp' or rule.get('from_port') != 443 or rule.get('to_port') != 443:
                raise ValueError('The exception permits TCP/443 only')
    if public_rules != ['egress_https']:
        raise ValueError('Expected exactly one bounded public HTTPS rule')


def configuration():
    with (ROOT / 'terraform/modules/eks/main.tf').open() as source:
        return normalize(hcl2.load(source))['module'][0]['eks']


if __name__ == '__main__':
    check(configuration())
    print('PASS: public node egress is exactly TCP/443; no default all-port egress')
