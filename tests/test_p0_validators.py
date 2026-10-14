"""Mutation checks: the P0 validators must reject concrete regressions."""

from __future__ import annotations

import contextlib
import copy
import importlib.util
import io
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]


def load_validator(name: str, filename: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


network = load_validator("network_validator", "validate-network-policies.py")
capacity = load_validator("capacity_validator", "validate-capacity.py")


class NetworkPolicyMutationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.policies = [
            policy
            for policy in network.yaml.safe_load_all(network.POLICY_FILE.read_text())
            if isinstance(policy, dict)
        ]
        self.grafana = network.endpoint("monitoring", {"app.kubernetes.io/name": "grafana"})
        self.prometheus = network.endpoint("monitoring", {"app.kubernetes.io/name": "prometheus"})
        self.unrelated = network.endpoint("monitoring", {"app": "unrelated"})
        self.application = network.endpoint(
            "platform-prod", {"app.kubernetes.io/name": "platform-app"}
        )

    def test_missing_grafana_egress_blocks_datasource(self) -> None:
        self.assertTrue(network.connection_allowed(self.policies, self.grafana, self.prometheus, 9090))
        mutated = copy.deepcopy(self.policies)
        next(p for p in mutated if p["metadata"]["name"] == "grafana-traffic")["spec"]["egress"] = []
        self.assertFalse(network.connection_allowed(mutated, self.grafana, self.prometheus, 9090))

    def test_missing_prometheus_ingress_blocks_datasource(self) -> None:
        self.assertTrue(network.connection_allowed(self.policies, self.grafana, self.prometheus, 9090))
        mutated = copy.deepcopy(self.policies)
        next(p for p in mutated if p["metadata"]["name"] == "prometheus-ingress")["spec"]["ingress"] = []
        self.assertFalse(network.connection_allowed(mutated, self.grafana, self.prometheus, 9090))

    def test_missing_default_deny_opens_unrelated_ingress(self) -> None:
        self.assertFalse(network.connection_allowed(self.policies, self.application, self.unrelated, 8080))
        mutated = [p for p in self.policies if p["metadata"]["name"] != "monitoring-default-deny"]
        self.assertTrue(network.connection_allowed(mutated, self.application, self.unrelated, 8080))


class CapacityMutationTests(unittest.TestCase):
    def test_inflated_prometheus_request_fails_budget_and_quota(self) -> None:
        original_run_helm = capacity.run_helm

        def inflated_helm(args):
            documents = original_run_helm(args)
            if "monitoring/prometheus/values-prod.yaml" in args:
                for document in documents:
                    if document.get("kind") == "Prometheus":
                        document["spec"]["resources"]["requests"]["cpu"] = "8000m"
            return documents

        output = io.StringIO()
        with mock.patch.object(capacity, "run_helm", side_effect=inflated_helm):
            with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
                result = capacity.main()
        self.assertEqual(result, 1, output.getvalue())
        self.assertIn("prod: monitoring requested CPU exceeds ResourceQuota", output.getvalue())
        self.assertIn("prod: CPU requests exceed planning budget", output.getvalue())


if __name__ == "__main__":
    unittest.main()
