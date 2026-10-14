"""Static observability contracts and in-memory negative fixtures; no cluster calls."""

from __future__ import annotations

import importlib.util
import io
import sys
import unittest
from pathlib import Path
from unittest import mock

import yaml


ROOT = Path(__file__).resolve().parents[1]


def documents(relative_path: str) -> list[dict]:
    return [item for item in yaml.safe_load_all((ROOT / relative_path).read_text()) if item]


def monitor_contracts(monitors: list[dict]) -> bool:
    """Reject duplicate/wildcard discovery and a ServiceMonitor without a Service."""
    named = {(item["kind"], item["metadata"]["name"]) for item in monitors
             if item["kind"] in ("ServiceMonitor", "PodMonitor")}
    if named != {("ServiceMonitor", "loki"), ("PodMonitor", "promtail")}:
        return False
    promtail = next(item for item in monitors if item["kind"] == "PodMonitor")
    selector = promtail["spec"]["selector"]["matchLabels"]
    return (selector.get("app.kubernetes.io/name") == "promtail"
            and selector.get("app.kubernetes.io/instance") == "loki-stack"
            and [endpoint["port"] for endpoint in promtail["spec"]["podMetricsEndpoints"]]
            == ["http-metrics"])


def loki_client_contract(values: dict) -> bool:
    return (values["loki"]["config"]["auth_enabled"] is False
            and values["promtail"]["config"]["clients"]
            == [{"url": "http://loki-stack:3100/loki/api/v1/push"}])


class ObservabilityTests(unittest.TestCase):
    def test_monitors_are_specific(self) -> None:
        monitors = documents("monitoring/observability/01-observability-stack-monitoring.yaml")
        self.assertTrue(monitor_contracts(monitors))
        self.assertFalse(monitor_contracts(monitors + [{"kind": "ServiceMonitor", "metadata": {"name": "promtail"}}]))
        mutated = yaml.safe_load(yaml.safe_dump(monitors))
        next(item for item in mutated if item["kind"] == "PodMonitor")["spec"]["selector"]["matchLabels"] = {}
        self.assertFalse(monitor_contracts(mutated))

    def test_loki_single_tenant_client_and_wrong_url_rejected(self) -> None:
        values = documents("monitoring/loki/loki-stack-values.yaml")[0]
        self.assertTrue(loki_client_contract(values))
        mutated = yaml.safe_load(yaml.safe_dump(values))
        mutated["promtail"]["config"]["clients"][0]["url"] = "http://loki:3100/loki/api/v1/push"
        self.assertFalse(loki_client_contract(mutated))

    def test_alertmanager_rule_is_replica_aware(self) -> None:
        rule = documents("monitoring/prometheus/rules-platform-app.yaml")[0]
        alerts = [entry for group in rule["spec"]["groups"] for entry in group["rules"]]
        expression = next(item["expr"] for item in alerts if item.get("alert") == "AlertmanagerClusterUnhealthy")
        self.assertIn("kube_statefulset_status_replicas_ready", expression)
        self.assertIn("kube_statefulset_replicas", expression)
        self.assertNotIn("< 3", expression)

    def test_argocd_uses_destination_namespace_only(self) -> None:
        for environment in ("dev", "staging", "prod"):
            app = documents(f"gitops/argocd/monitoring-{environment}.yaml")[0]
            self.assertEqual(app["spec"]["destination"]["namespace"], "monitoring")
            self.assertTrue(all("namespace" not in source for source in app["spec"]["sources"]))

    def test_missing_promtool_fails_closed(self) -> None:
        module = self.rule_checker()
        rule_path = ROOT / "monitoring/prometheus/rules-platform-app.yaml"
        with mock.patch.object(module.sys, "argv", ["check-prometheus-rules.py", str(rule_path)]), \
             mock.patch.object(module.shutil, "which", return_value=None):
            self.assertEqual(module.main(), 2)

    @staticmethod
    def rule_checker():
        spec = importlib.util.spec_from_file_location("rule_checker", ROOT / "scripts/check-prometheus-rules.py")
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        with mock.patch.object(sys, "dont_write_bytecode", True):
            spec.loader.exec_module(module)
        return module

    def test_no_rule_groups_fails_closed(self) -> None:
        module = self.rule_checker()
        with mock.patch.object(module.sys, "argv", ["check-prometheus-rules.py", "-"]), \
             mock.patch.object(module.sys, "stdin", io.StringIO("kind: ConfigMap\n")):
            self.assertEqual(module.main(), 1)

    def test_invalid_groups_shape_fails_closed(self) -> None:
        module = self.rule_checker()
        manifest = "kind: PrometheusRule\nspec:\n  groups: invalid\n"
        with mock.patch.object(module.sys, "argv", ["check-prometheus-rules.py", "-"]), \
             mock.patch.object(module.sys, "stdin", io.StringIO(manifest)):
            self.assertEqual(module.main(), 1)


if __name__ == "__main__":
    unittest.main()
