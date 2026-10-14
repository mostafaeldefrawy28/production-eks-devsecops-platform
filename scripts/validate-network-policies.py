#!/usr/bin/env python3
"""Evaluate the repository's required monitoring paths against NetworkPolicy rules."""

from __future__ import annotations

import sys
import subprocess
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML is required; no dependency was installed automatically.", file=sys.stderr)
    raise SystemExit(2)


ROOT = Path(__file__).resolve().parents[1]
POLICY_FILE = ROOT / "monitoring" / "rbac" / "01-network-policies.yaml"


def selector_matches(selector: dict[str, Any], labels: dict[str, str]) -> bool:
    for key, value in selector.get("matchLabels", {}).items():
        if labels.get(key) != value:
            return False
    for expression in selector.get("matchExpressions", []):
        key = expression["key"]
        operator = expression["operator"]
        values = expression.get("values", [])
        if operator == "Exists" and key not in labels:
            return False
        if operator == "DoesNotExist" and key in labels:
            return False
        if operator == "In" and labels.get(key) not in values:
            return False
        if operator == "NotIn" and labels.get(key) in values:
            return False
    return True


def peer_matches(peer: dict[str, Any], endpoint: dict[str, Any], policy_namespace: str) -> bool:
    # ipBlock rules are intentionally not treated as pod-selector matches. This
    # prevents broad API/webhook CIDRs from hiding a missing workload rule.
    if "ipBlock" in peer:
        return False
    namespace_selector = peer.get("namespaceSelector")
    if namespace_selector is None:
        if endpoint["namespace"] != policy_namespace:
            return False
    elif not selector_matches(namespace_selector, endpoint["namespace_labels"]):
        return False
    pod_selector = peer.get("podSelector")
    return pod_selector is None or selector_matches(pod_selector, endpoint["labels"])


def port_matches(rule: dict[str, Any], port: int, protocol: str) -> bool:
    ports = rule.get("ports")
    if ports is None:
        return True
    return any(
        item.get("port") == port and item.get("protocol", "TCP") == protocol
        for item in ports
    )


def direction_allowed(
    policies: list[dict[str, Any]],
    endpoint: dict[str, Any],
    peer: dict[str, Any],
    direction: str,
    port: int,
    protocol: str,
) -> bool:
    selected = []
    for policy in policies:
        policy_namespace = policy["metadata"].get("namespace", "default")
        if endpoint["namespace"] != policy_namespace:
            continue
        spec = policy["spec"]
        if direction not in spec.get("policyTypes", []):
            continue
        if selector_matches(spec.get("podSelector", {}), endpoint["labels"]):
            selected.append(policy)
    if not selected:
        return True

    rule_key = "egress" if direction == "Egress" else "ingress"
    peer_key = "to" if direction == "Egress" else "from"
    for policy in selected:
        policy_namespace = policy["metadata"].get("namespace", "default")
        for rule in policy["spec"].get(rule_key, []):
            if not port_matches(rule, port, protocol):
                continue
            peers = rule.get(peer_key)
            if peers is None or any(peer_matches(item, peer, policy_namespace) for item in peers):
                return True
    return False


def endpoint(namespace: str, labels: dict[str, str]) -> dict[str, Any]:
    namespace_labels = {"kubernetes.io/metadata.name": namespace}
    if namespace.startswith("platform-"):
        namespace_labels["platform.example.com/environment"] = namespace.removeprefix("platform-")
    return {"namespace": namespace, "namespace_labels": namespace_labels, "labels": labels}


def render_chart(args: list[str]) -> list[dict[str, Any]]:
    result = subprocess.run(
        ["helm", "template", *args], cwd=ROOT, capture_output=True, text=True, check=False
    )
    if result.returncode:
        raise RuntimeError(f"helm template failed (exit {result.returncode}): {result.stderr.strip()}")
    return [doc for doc in yaml.safe_load_all(result.stdout) if isinstance(doc, dict)]


def pod_labels(documents: list[dict[str, Any]], kind: str, name: str) -> dict[str, str]:
    matches = [
        doc for doc in documents
        if doc.get("kind") == kind and doc.get("metadata", {}).get("name") == name
    ]
    if len(matches) != 1:
        raise AssertionError(f"expected one rendered {kind}/{name}, found {len(matches)}")
    return matches[0]["spec"]["template"]["metadata"]["labels"]


def verify_rendered_labels(endpoints: dict[str, dict[str, Any]]) -> None:
    prometheus_docs = render_chart([
        "kube-prometheus-stack", "prometheus-community/kube-prometheus-stack",
        "--version", "54.2.2", "--namespace", "monitoring",
        "-f", "monitoring/prometheus/kube-prometheus-stack-values.yaml",
        "-f", "monitoring/prometheus/values-prod.yaml",
    ])
    loki_docs = render_chart([
        "loki-stack", "grafana/loki-stack", "--version", "2.10.3",
        "--namespace", "monitoring", "-f", "monitoring/loki/loki-stack-values.yaml",
        "-f", "monitoring/loki/values-prod.yaml",
    ])
    app_docs = render_chart([
        "platform-app", "helm/platform-app", "-f", "helm/platform-app/values.yaml",
        "-f", "helm/platform-app/values-prod.yaml",
    ])
    rendered = {
        "grafana": pod_labels(prometheus_docs, "Deployment", "kube-prometheus-stack-grafana"),
        "kube-state-metrics": pod_labels(prometheus_docs, "Deployment", "kube-prometheus-stack-kube-state-metrics"),
        "node-exporter": pod_labels(prometheus_docs, "DaemonSet", "kube-prometheus-stack-prometheus-node-exporter"),
        "loki": pod_labels(loki_docs, "StatefulSet", "loki-stack"),
        "promtail": pod_labels(loki_docs, "DaemonSet", "loki-stack-promtail"),
        "application": pod_labels(app_docs, "Deployment", "platform-app"),
    }
    for name, actual in rendered.items():
        for key, value in endpoints[name]["labels"].items():
            if actual.get(key) != value:
                raise AssertionError(
                    f"{name} rendered pod label {key!r} is {actual.get(key)!r}, expected {value!r}"
                )
    namespace = next(
        doc for doc in app_docs
        if doc.get("kind") == "Namespace" and doc.get("metadata", {}).get("name") == "platform-prod"
    )
    if namespace["metadata"]["labels"].get("platform.example.com/environment") != "prod":
        raise AssertionError("platform-prod namespace is missing its environment label")


def connection_allowed(
    policies: list[dict[str, Any]],
    source: dict[str, Any],
    destination: dict[str, Any],
    port: int,
    protocol: str = "TCP",
) -> bool:
    return direction_allowed(policies, source, destination, "Egress", port, protocol) and direction_allowed(
        policies, destination, source, "Ingress", port, protocol
    )


def main() -> int:
    policies = [
        document
        for document in yaml.safe_load_all(POLICY_FILE.read_text())
        if isinstance(document, dict) and document.get("kind") == "NetworkPolicy"
    ]
    monitoring = "monitoring"
    endpoints = {
        "prometheus": endpoint(monitoring, {"app.kubernetes.io/name": "prometheus"}),
        "alertmanager": endpoint(monitoring, {"app.kubernetes.io/name": "alertmanager"}),
        "grafana": endpoint(monitoring, {"app.kubernetes.io/name": "grafana"}),
        "loki": endpoint(monitoring, {"app": "loki"}),
        "promtail": endpoint(monitoring, {"app.kubernetes.io/name": "promtail"}),
        "kube-state-metrics": endpoint(monitoring, {"app.kubernetes.io/name": "kube-state-metrics"}),
        "node-exporter": endpoint(monitoring, {"app.kubernetes.io/name": "prometheus-node-exporter"}),
        "application": endpoint("platform-prod", {"app.kubernetes.io/name": "platform-app"}),
        "ingress-nginx": endpoint("ingress-nginx", {"app.kubernetes.io/name": "ingress-nginx"}),
        "coredns": endpoint("kube-system", {"k8s-app": "kube-dns"}),
        "unrelated": endpoint(monitoring, {"app": "unrelated"}),
    }
    try:
        verify_rendered_labels(endpoints)
    except (AssertionError, RuntimeError, StopIteration) as error:
        print(f"FAIL: rendered label check: {error}", file=sys.stderr)
        return 1

    required = [
        ("grafana", "prometheus", 9090, "TCP"),
        ("grafana", "loki", 3100, "TCP"),
        ("grafana", "alertmanager", 9093, "TCP"),
        ("promtail", "loki", 3100, "TCP"),
        ("prometheus", "alertmanager", 9093, "TCP"),
        ("alertmanager", "alertmanager", 9094, "TCP"),
        ("alertmanager", "alertmanager", 9094, "UDP"),
        ("prometheus", "kube-state-metrics", 8080, "TCP"),
        ("prometheus", "node-exporter", 9100, "TCP"),
        ("prometheus", "promtail", 3101, "TCP"),
        ("prometheus", "application", 8080, "TCP"),
        ("prometheus", "coredns", 9153, "TCP"),
        ("ingress-nginx", "grafana", 3000, "TCP"),
    ]
    forbidden = [
        ("grafana", "node-exporter", 9100, "TCP"),
        ("promtail", "prometheus", 9090, "TCP"),
        ("application", "loki", 3100, "TCP"),
        ("unrelated", "loki", 3100, "TCP"),
        ("application", "unrelated", 8080, "TCP"),
    ]

    failures: list[str] = []
    for source, destination, port, protocol in required:
        allowed = connection_allowed(
            policies, endpoints[source], endpoints[destination], port, protocol
        )
        print(f"{'ALLOW' if allowed else 'DENY ':5} required  {source} -> {destination} {protocol}/{port}")
        if not allowed:
            failures.append(f"required path blocked: {source} -> {destination} {protocol}/{port}")
    for source, destination, port, protocol in forbidden:
        allowed = connection_allowed(
            policies, endpoints[source], endpoints[destination], port, protocol
        )
        print(f"{'ALLOW' if allowed else 'DENY ':5} forbidden {source} -> {destination} {protocol}/{port}")
        if allowed:
            failures.append(f"forbidden path allowed: {source} -> {destination} {protocol}/{port}")

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}", file=sys.stderr)
        return 1
    print("PASS: required pod-selector paths are allowed in both directions; negative cases remain denied.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
