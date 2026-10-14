#!/usr/bin/env python3
"""Render project charts and validate the documented static capacity profiles."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML is required; no dependency was installed automatically.", file=sys.stderr)
    raise SystemExit(2)


ROOT = Path(__file__).resolve().parents[1]
CPU_FACTORS = {"n": 1e-9, "u": 1e-6, "m": 1e-3, "": 1.0}
MEMORY_FACTORS = {
    "Ki": 1024,
    "Mi": 1024**2,
    "Gi": 1024**3,
    "K": 1000,
    "M": 1000**2,
    "G": 1000**3,
    "": 1,
}


def run_helm(args: list[str]) -> list[dict[str, Any]]:
    result = subprocess.run(
        ["helm", "template", *args],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(result.stderr, file=sys.stderr)
        raise RuntimeError(f"helm template failed with exit code {result.returncode}")
    return [doc for doc in yaml.safe_load_all(result.stdout) if isinstance(doc, dict)]


def cpu(value: Any) -> float:
    match = re.fullmatch(r"([0-9.]+)(n|u|m)?", str(value))
    if not match:
        raise ValueError(f"unsupported CPU quantity: {value}")
    return float(match.group(1)) * CPU_FACTORS[match.group(2) or ""]


def memory(value: Any) -> float:
    match = re.fullmatch(r"([0-9.]+)(Ki|Mi|Gi|K|M|G)?", str(value))
    if not match:
        raise ValueError(f"unsupported memory quantity: {value}")
    return float(match.group(1)) * MEMORY_FACTORS[match.group(2) or ""] / 1024**3


def resource_pair(resources: dict[str, Any], field: str) -> tuple[float, float]:
    values = resources.get(field, {})
    return cpu(values["cpu"]), memory(values["memory"])


def pod_resources(
    pod_spec: dict[str, Any], workload: str, require_explicit: bool = True
) -> tuple[float, float, float, float]:
    regular = pod_spec.get("containers", [])
    init = pod_spec.get("initContainers", [])
    if require_explicit:
        for container in regular + init:
            resources = container.get("resources") or {}
            for field in ("requests", "limits"):
                if not {"cpu", "memory"}.issubset(resources.get(field, {})):
                    raise AssertionError(
                        f"{workload}/{container.get('name')} lacks explicit {field} CPU/memory"
                    )

    regular_request = [0.0, 0.0]
    regular_limit = [0.0, 0.0]
    for container in regular:
        request = resource_pair(container["resources"], "requests")
        limit = resource_pair(container["resources"], "limits")
        regular_request[0] += request[0]
        regular_request[1] += request[1]
        regular_limit[0] += limit[0]
        regular_limit[1] += limit[1]

    # Kubernetes schedules the larger of summed regular containers or each init
    # container for each resource dimension.
    init_requests = [resource_pair(c["resources"], "requests") for c in init]
    init_limits = [resource_pair(c["resources"], "limits") for c in init]
    return (
        max([regular_request[0], *(x[0] for x in init_requests)]),
        max([regular_request[1], *(x[1] for x in init_requests)]),
        max([regular_limit[0], *(x[0] for x in init_limits)]),
        max([regular_limit[1], *(x[1] for x in init_limits)]),
    )


def multiply(values: tuple[float, float, float, float], count: int) -> list[float]:
    return [value * count for value in values]


def add(total: list[float], values: list[float]) -> None:
    for index, value in enumerate(values):
        total[index] += value


def controller_reloader_resources(documents: list[dict[str, Any]]) -> tuple[float, float, float, float]:
    operator = next(
        doc
        for doc in documents
        if doc.get("kind") == "Deployment"
        and doc.get("metadata", {}).get("name") == "kube-prometheus-stack-operator"
    )
    args = operator["spec"]["template"]["spec"]["containers"][0].get("args", [])
    parsed = {arg.split("=", 1)[0]: arg.split("=", 1)[1] for arg in args if "=" in arg}
    return (
        cpu(parsed["--config-reloader-cpu-request"]),
        memory(parsed["--config-reloader-memory-request"]),
        cpu(parsed["--config-reloader-cpu-limit"]),
        memory(parsed["--config-reloader-memory-limit"]),
    )


def rendered_totals(environment: str, nodes: int) -> tuple[list[float], list[float]]:
    prometheus_docs = run_helm(
        [
            "kube-prometheus-stack",
            "prometheus-community/kube-prometheus-stack",
            "--version",
            "54.2.2",
            "--namespace",
            "monitoring",
            "-f",
            "monitoring/prometheus/kube-prometheus-stack-values.yaml",
            "-f",
            f"monitoring/prometheus/values-{environment}.yaml",
        ]
    )
    loki_docs = run_helm(
        [
            "loki",
            "grafana/loki-stack",
            "--version",
            "2.10.3",
            "--namespace",
            "monitoring",
            "-f",
            "monitoring/loki/loki-stack-values.yaml",
            "-f",
            f"monitoring/loki/values-{environment}.yaml",
        ]
    )
    app_docs = run_helm(
        [
            "platform-app",
            "helm/platform-app",
            "-f",
            "helm/platform-app/values.yaml",
            "-f",
            f"helm/platform-app/values-{environment}.yaml",
        ]
    )

    monitoring = [0.0, 0.0, 0.0, 0.0]
    application = [0.0, 0.0, 0.0, 0.0]

    for documents, total in ((prometheus_docs, monitoring), (loki_docs, monitoring), (app_docs, application)):
        hpa_replicas = {
            doc["spec"]["scaleTargetRef"]["name"]: int(doc["spec"]["minReplicas"])
            for doc in documents
            if doc.get("kind") == "HorizontalPodAutoscaler"
        }
        for doc in documents:
            kind = doc.get("kind")
            metadata = doc.get("metadata", {})
            name = metadata.get("name", "unnamed")
            if kind in {"Job", "Pod"}:
                # Hook/test pods are not part of steady-state capacity. Jobs are
                # still checked for explicit resources when rendered by the chart.
                if kind == "Job":
                    pod_resources(doc["spec"]["template"]["spec"], f"{kind}/{name}")
                continue
            if kind not in {"Deployment", "StatefulSet", "DaemonSet"}:
                continue
            spec = doc["spec"]
            count = nodes if kind == "DaemonSet" else int(
                spec.get("replicas", hpa_replicas.get(name, 1))
            )
            values = pod_resources(spec["template"]["spec"], f"{kind}/{name}")
            add(total, multiply(values, count))

    # Prometheus Operator materializes these custom resources into StatefulSets.
    # The rendered CR includes the primary container resources; the operator flags
    # carry the config-reloader resources added to every replica.
    reloader = controller_reloader_resources(prometheus_docs)
    for doc in prometheus_docs:
        if doc.get("kind") not in {"Prometheus", "Alertmanager"}:
            continue
        spec = doc["spec"]
        replicas = int(spec.get("replicas", 1))
        primary = (
            *resource_pair(spec["resources"], "requests"),
            *resource_pair(spec["resources"], "limits"),
        )
        combined = tuple(primary[index] + reloader[index] for index in range(4))
        add(monitoring, multiply(combined, replicas))

    return monitoring, application


def tfvars_value(environment: str, key: str) -> str:
    path = ROOT / "terraform" / "envs" / environment / "terraform.tfvars.example"
    match = re.search(rf"^{re.escape(key)}\s*=\s*(.+)$", path.read_text(), re.MULTILINE)
    if not match:
        raise AssertionError(f"{key} missing from {path.relative_to(ROOT)}")
    return match.group(1).strip()


def main() -> int:
    config = json.loads((ROOT / "capacity" / "profiles.json").read_text())
    reserve = float(config["planning_reserve_percent"]) / 100
    failures: list[str] = []
    rbac_documents = list(
        yaml.safe_load_all((ROOT / "monitoring" / "rbac" / "00-rbac-prometheus.yaml").read_text())
    )
    quota = next(doc for doc in rbac_documents if isinstance(doc, dict) and doc.get("kind") == "ResourceQuota")
    quota_hard = quota["spec"]["hard"]
    quota_values = [
        cpu(quota_hard["requests.cpu"]),
        memory(quota_hard["requests.memory"]),
        cpu(quota_hard["limits.cpu"]),
        memory(quota_hard["limits.memory"]),
    ]

    print("ENV      REQUEST CPU/MEM    LIMIT CPU/MEM       80% PLANNING BUDGET")
    for environment, profile in config["profiles"].items():
        nodes = int(profile["nodes"])
        expected_type = f'["{profile["instance_type"]}"]'
        if tfvars_value(environment, "node_instance_types") != expected_type:
            failures.append(f"{environment}: Terraform instance type differs from capacity profile")
        if int(tfvars_value(environment, "node_desired_size")) != nodes:
            failures.append(f"{environment}: Terraform desired size differs from capacity profile")

        try:
            monitoring, application = rendered_totals(environment, nodes)
        except (AssertionError, KeyError, RuntimeError, ValueError) as error:
            failures.append(f"{environment}: {error}")
            continue

        total = [monitoring[index] + application[index] for index in range(4)]
        quota_names = ("requested CPU", "requested memory", "limited CPU", "limited memory")
        for index, quota_value in enumerate(quota_values):
            if monitoring[index] > quota_value:
                failures.append(
                    f"{environment}: monitoring {quota_names[index]} exceeds ResourceQuota"
                )
        raw_cpu = nodes * float(profile["vcpu_per_node"])
        raw_memory = nodes * float(profile["memory_gib_per_node"])
        budget_cpu = raw_cpu * (1 - reserve)
        budget_memory = raw_memory * (1 - reserve)
        print(
            f"{environment:<8} {total[0]:>5.3f} CPU/{total[1]:>5.2f}Gi  "
            f"{total[2]:>5.2f} CPU/{total[3]:>5.2f}Gi  "
            f"{budget_cpu:>4.1f} CPU/{budget_memory:>4.1f}Gi"
        )
        if total[0] > budget_cpu:
            failures.append(f"{environment}: CPU requests exceed planning budget")
        if total[1] > budget_memory:
            failures.append(f"{environment}: memory requests exceed planning budget")

        # Production hard anti-affinity needs at least one node per replica.
        if environment == "prod":
            if nodes < 3:
                failures.append("prod: fewer than three nodes for required HA anti-affinity")

    if failures:
        for failure in failures:
            print(f"FAIL: {failure}", file=sys.stderr)
        return 1
    print("PASS: rendered requests fit the documented profiles with a 20% raw-capacity reserve.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
