#!/usr/bin/env python3
from __future__ import annotations

import configparser
import ipaddress
import re
import sys
from pathlib import Path

import yaml


ONPREM_ROOT = Path(__file__).resolve().parents[1]
EXPECTED_NODES = {
    "cp1": ("control_plane", "192.168.57.11"),
    "cp2": ("control_plane", "192.168.57.12"),
    "cp3": ("control_plane", "192.168.57.13"),
    "worker1": ("worker", "192.168.57.21"),
    "worker2": ("worker", "192.168.57.22"),
    "worker3": ("worker", "192.168.57.23"),
}
REQUIRED_PHASE_TWO_PATHS = (
    "ansible/playbooks/02-container-runtime.yml",
    "ansible/playbooks/03-kubernetes-packages.yml",
    "ansible/playbooks/04-api-ha.yml",
    "ansible/playbooks/05-bootstrap-first-control-plane.yml",
    "ansible/playbooks/06-join-control-planes.yml",
    "ansible/playbooks/07-join-workers.yml",
    "ansible/roles/containerd/tasks/main.yml",
    "ansible/roles/kubernetes/tasks/main.yml",
    "ansible/roles/haproxy/templates/haproxy.cfg.j2",
    "ansible/roles/keepalived/templates/keepalived.conf.j2",
)


def fail(message: str) -> None:
    raise AssertionError(message)


def load_yaml(path: Path):
    with path.open(encoding="utf-8") as stream:
        return yaml.safe_load(stream)


def load_properties(path: Path) -> dict[str, str]:
    properties: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        key, separator, value = line.partition("=")
        if not separator:
            fail(f"Invalid properties line in {path.name}: {raw_line}")
        properties[key] = value
    return properties


def validate_yaml() -> None:
    for path in sorted(ONPREM_ROOT.rglob("*.yml")):
        load_yaml(path)
        print(f"YAML_OK {path.relative_to(ONPREM_ROOT)}")


def validate_topology() -> None:
    config = load_yaml(ONPREM_ROOT / "config" / "lab.yml")
    network = ipaddress.ip_network(config["network_cidr"])
    vip = ipaddress.ip_address(config["api_vip"])
    nodes = config["nodes"]

    if network != ipaddress.ip_network("192.168.57.0/24"):
        fail(f"Unexpected lab network: {network}")
    if vip != ipaddress.ip_address("192.168.57.10") or vip not in network:
        fail(f"Unexpected API VIP: {vip}")
    if len(nodes) != 6:
        fail(f"Expected six nodes, found {len(nodes)}")

    actual = {node["name"]: (node["role"], node["ip"]) for node in nodes}
    if actual != EXPECTED_NODES:
        fail(f"Topology mismatch: {actual}")

    addresses = [ipaddress.ip_address(node["ip"]) for node in nodes]
    if len(addresses) != len(set(addresses)):
        fail("Node IP addresses must be unique")
    if vip in addresses:
        fail("The API VIP must not overlap a node address")
    if not all(address in network for address in addresses):
        fail("Every node address must belong to the lab network")

    for profile_name, profile in config["profiles"].items():
        for role in ("control_plane", "worker"):
            if profile[role]["memory_mb"] < 512:
                fail(f"{profile_name}/{role} memory is below 512 MiB")
            if profile[role]["cpus"] < 1:
                fail(f"{profile_name}/{role} must have at least one CPU")

    demo = config["profiles"]["demo"]
    if demo["control_plane"]["memory_mb"] < 1536:
        fail("demo control planes require at least 1536 MiB")
    if demo["worker"]["memory_mb"] < 640:
        fail("demo workers require at least 640 MiB")
    if demo["control_plane"]["cpus"] < 1:
        fail("demo control planes require at least one CPU")

    lite = config["profiles"]["lite"]
    if lite["control_plane"]["memory_mb"] < 2048:
        fail("lite control planes require at least 2048 MiB for kubeadm")
    if lite["control_plane"]["cpus"] < 2:
        fail("lite control planes require at least two CPUs for kubeadm")

    kubernetes = config["kubernetes"]
    if kubernetes["local_api_backend_port"] == config["api_port"]:
        fail("Co-located HAProxy and kube-apiserver must use different listen ports")
    for cidr_name in ("pod_cidr", "service_cidr"):
        if ipaddress.ip_network(kubernetes[cidr_name]).overlaps(network):
            fail(f"{cidr_name} must not overlap the lab network")

    print("TOPOLOGY_OK six nodes, resource guardrails, non-overlapping networks, reserved VIP")


def validate_inventory() -> None:
    parser = configparser.ConfigParser(allow_no_value=True, delimiters=("=",))
    parser.optionxform = str
    parser.read(ONPREM_ROOT / "ansible" / "inventory" / "hosts.ini")

    inventory_text = (ONPREM_ROOT / "ansible" / "inventory" / "hosts.ini").read_text()
    for node_name, (_, node_ip) in EXPECTED_NODES.items():
        pattern = rf"(?m)^{re.escape(node_name)}\s+ansible_host={re.escape(node_ip)}\s+node_ip={re.escape(node_ip)}$"
        if not re.search(pattern, inventory_text):
            fail(f"Inventory is missing {node_name} at {node_ip}")

    print("INVENTORY_OK all six static inventory entries match lab.yml")


def validate_phase_boundary() -> None:
    phase_one_paths = [
        ONPREM_ROOT / "ansible" / "roles" / "common" / "tasks" / "main.yml",
        ONPREM_ROOT / "ansible" / "roles" / "kernel" / "tasks" / "main.yml",
        ONPREM_ROOT / "ansible" / "playbooks" / "01-os-baseline.yml",
    ]
    forbidden = re.compile(r"\b(kubeadm|kubelet|kubectl|containerd)\b", re.IGNORECASE)
    for path in phase_one_paths:
        match = forbidden.search(path.read_text(encoding="utf-8"))
        if match:
            fail(f"Phase 2 package found in Phase 1 automation: {path}: {match.group(0)}")

    print("BOUNDARY_OK Phase 1 automation does not install Kubernetes or containerd")


def validate_phase_two() -> None:
    for relative_path in REQUIRED_PHASE_TWO_PATHS:
        if not (ONPREM_ROOT / relative_path).is_file():
            fail(f"Missing Phase 2 path: {relative_path}")

    versions = load_properties(ONPREM_ROOT / "versions.env")
    required_versions = (
        "CONTAINERD_PACKAGE",
        "CONTAINERD_MIN_VERSION",
        "KUBERNETES_MINOR",
        "KUBERNETES_VERSION",
        "KUBERNETES_PACKAGE_VERSION",
    )
    for key in required_versions:
        if not versions.get(key):
            fail(f"versions.env is missing {key}")

    kubernetes_version = versions["KUBERNETES_VERSION"]
    if versions["KUBERNETES_MINOR"] != f"v{'.'.join(kubernetes_version.split('.')[:2])}":
        fail("KUBERNETES_MINOR does not match KUBERNETES_VERSION")
    if not versions["KUBERNETES_PACKAGE_VERSION"].startswith(f"{kubernetes_version}-"):
        fail("KUBERNETES_PACKAGE_VERSION does not match KUBERNETES_VERSION")

    haproxy = (ONPREM_ROOT / "ansible/roles/haproxy/templates/haproxy.cfg.j2").read_text()
    keepalived = (ONPREM_ROOT / "ansible/roles/keepalived/templates/keepalived.conf.j2").read_text()
    if "kubernetes_api_vip" not in haproxy or "kubernetes_api_backend_port" not in haproxy:
        fail("HAProxy must connect the API VIP to the local backend port")
    if "unicast_peer" not in keepalived or "check_haproxy" not in keepalived:
        fail("Keepalived must use unicast peers and track HAProxy health")

    print("PHASE2_OK central pins, runtime, HA endpoint, bootstrap and join automation")


def validate_vagrantfile() -> None:
    vagrantfile = (ONPREM_ROOT / "Vagrantfile").read_text(encoding="utf-8")
    required_tokens = (
        'require "yaml"',
        'private_network',
        'provider "virtualbox"',
        'insert_key = false',
        'linked_clone = true',
    )
    for token in required_tokens:
        if token not in vagrantfile:
            fail(f"Vagrantfile is missing required token: {token}")
    print("VAGRANTFILE_OK topology is data-driven and VirtualBox-specific")


def main() -> int:
    validate_yaml()
    validate_topology()
    validate_inventory()
    validate_phase_boundary()
    validate_phase_two()
    validate_vagrantfile()
    print("On-prem Phase 1 and Phase 2 static validation passed.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (AssertionError, KeyError, TypeError, ValueError, yaml.YAMLError) as error:
        print(f"STATIC_VALIDATION_FAILED: {error}", file=sys.stderr)
        sys.exit(1)
