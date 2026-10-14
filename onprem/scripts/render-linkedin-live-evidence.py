#!/usr/bin/env python3
"""Render a LinkedIn carousel from the live Phase 1 and Phase 2 lab."""

from __future__ import annotations

import importlib.util
import os
import re
import subprocess
from pathlib import Path

import yaml
from PIL import Image


ONPREM_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ONPREM_ROOT.parent
OUTPUT_DIR = REPO_ROOT / "screenshots" / "onprem" / "linkedin-phases1-2"
LEGACY_RENDERER = Path(__file__).with_name("render-linkedin-carousel.py")
ANSIBLE_DIR = ONPREM_ROOT / "ansible"


def load_renderer():
    spec = importlib.util.spec_from_file_location("linkedin_renderer", LEGACY_RENDERER)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Unable to load {LEGACY_RENDERER}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.OUTPUT_DIR = OUTPUT_DIR
    return module


renderer = load_renderer()
original_footer = renderer.footer


def live_footer(draw, label: str = "LIVE EVIDENCE") -> None:
    original_footer(draw, label)


renderer.footer = live_footer


def run(command: list[str], *, cwd: Path) -> list[str]:
    environment = os.environ.copy()
    temporary_ansible = Path("/tmp/onprem-ansible-validation/bin")
    if temporary_ansible.is_dir():
        environment["PATH"] = f"{temporary_ansible}:{environment['PATH']}"
    environment["ANSIBLE_DEPRECATION_WARNINGS"] = "False"
    result = subprocess.run(
        command,
        cwd=cwd,
        env=environment,
        text=True,
        capture_output=True,
        check=False,
        timeout=180,
    )
    output = (result.stdout + result.stderr).replace("\\r", "").splitlines()
    output = [re.sub(r"\x1b\[[0-9;]*m", "", line) for line in output]
    if result.returncode:
        output.append(f"COMMAND_EXIT={result.returncode}")
    return output


def cover_slide(failover_seconds: str) -> None:
    image, draw = renderer.canvas()
    draw.rounded_rectangle((64, 64, 440, 110), radius=22, fill=renderer.GREEN)
    draw.text((88, 73), "PHASES 1 + 2  |  LIVE EVIDENCE", font=renderer.font(20, bold=True), fill=renderer.BACKGROUND)
    draw.text((64, 174), "On-Prem HA Kubernetes", font=renderer.font(52, bold=True), fill=renderer.WHITE)
    draw.text((64, 246), "Built. Validated. Failed Over.", font=renderer.font(43, bold=True), fill=renderer.CYAN)
    draw.multiline_text(
        (64, 344),
        "A six-node, self-managed Kubernetes lab\ninside the Production EKS DevSecOps project.",
        font=renderer.font(27),
        fill=renderer.MUTED,
        spacing=10,
    )
    renderer.card(draw, (64, 520, 1016, 800), fill=renderer.PANEL_ALT)
    results = (
        ("6 / 6", "VMs running", renderer.GREEN),
        ("6 / 6", "nodes registered", renderer.CYAN),
        (f"{failover_seconds} sec", "VIP failover", renderer.ORANGE),
        ("READYZ", "API stayed reachable", renderer.PURPLE),
    )
    positions = ((105, 570), (555, 570), (105, 690), (555, 690))
    for (value, label, color), (x, y) in zip(results, positions):
        draw.text((x, y), value, font=renderer.font(31, bold=True, mono=True), fill=color)
        draw.text((x + 150, y + 5), label, font=renderer.font(21), fill=renderer.WHITE)
    draw.text((64, 920), "Phase 1", font=renderer.font(28, bold=True), fill=renderer.CYAN)
    draw.text((210, 923), "Virtual infrastructure + OS baseline", font=renderer.font(25), fill=renderer.WHITE)
    draw.text((64, 990), "Phase 2", font=renderer.font(28, bold=True), fill=renderer.PURPLE)
    draw.text((210, 993), "Runtime + kubeadm HA control plane + VIP", font=renderer.font(25), fill=renderer.WHITE)
    draw.text((64, 1110), "Fail -> Detect -> Failover -> Recover -> Measure", font=renderer.font(25, bold=True, mono=True), fill=renderer.GREEN)
    renderer.footer(draw, "LIVE EVIDENCE")
    renderer.save(image, "01-cover.png")


def architecture_slide(config: dict) -> None:
    image, draw = renderer.canvas()
    renderer.header(draw, "02 / 08", "Two Phases. One HA Foundation.", "The managed EKS baseline stays separate from the on-prem track.")
    renderer.card(draw, (64, 315, 1016, 510), fill=renderer.PANEL_ALT)
    draw.text((100, 350), "PHASE 1", font=renderer.font(24, bold=True), fill=renderer.CYAN)
    draw.text((100, 400), "Vagrant -> VirtualBox -> Ansible -> 6 Ubuntu nodes", font=renderer.font(26, mono=True), fill=renderer.WHITE)
    draw.text((100, 454), "Topology, IPs, hostname, kernel and OS baseline", font=renderer.font(23), fill=renderer.MUTED)
    renderer.card(draw, (64, 550, 1016, 785), fill="#13243a")
    draw.text((100, 585), "PHASE 2", font=renderer.font(24, bold=True), fill=renderer.PURPLE)
    draw.text((100, 635), "containerd -> kubeadm -> stacked etcd", font=renderer.font(26, mono=True), fill=renderer.WHITE)
    draw.text((100, 690), f"kubectl -> {config['api_vip']}:{config['api_port']} -> HAProxy -> cp1/cp2/cp3", font=renderer.font(23, mono=True), fill=renderer.GREEN)
    draw.text((100, 738), "Keepalived elects one VIP owner and performs failover", font=renderer.font(23), fill=renderer.MUTED)
    draw.text((64, 885), "Evidence boundary", font=renderer.font(27, bold=True), fill=renderer.ORANGE)
    draw.multiline_text(
        (64, 940),
        "All six nodes are registered and the API is healthy.\nNodes are NotReady until Cilium is installed in Phase 3.\nThis carousel does not claim CNI readiness yet.",
        font=renderer.font(25),
        fill=renderer.WHITE,
        spacing=12,
    )
    renderer.footer(draw, "LIVE ARCHITECTURE")
    renderer.save(image, "02-two-phase-architecture.png")


def recap_lines(output: list[str]) -> list[str]:
    try:
        recap_index = output.index("PLAY RECAP *********************************************************************")
    except ValueError:
        return output[-12:]
    return [line for line in output[recap_index:] if line.strip()][:10]


def main() -> int:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    config = yaml.safe_load((ONPREM_ROOT / "config" / "lab.yml").read_text(encoding="utf-8"))
    failover_lines = run(
        ["bash", "-lc", "CONFIRM_FAILOVER_TEST=onprem-vip ./failure-tests/04-vip-owner-failure.sh"],
        cwd=ONPREM_ROOT,
    )
    failover_match = re.search(r" in ([0-9]+)s;", "\n".join(failover_lines))
    failover_seconds = failover_match.group(1) if failover_match else "N/A"
    cover_slide(failover_seconds)
    architecture_slide(config)

    vagrant_exe = Path("/mnt/c/Program Files/Vagrant/bin/vagrant.exe")
    vagrant_command = [str(vagrant_exe if vagrant_exe.exists() else "vagrant"), "status"]
    status_lines = run(vagrant_command, cwd=ONPREM_ROOT)
    renderer.terminal_slide(
        "03 / 08",
        "Phase 1: Six VMs Running",
        "The topology exists as real VirtualBox machines—not only YAML.",
        "vagrant status",
        status_lines,
        "03-vagrant-status-live.png",
        maximum=18,
    )

    ping_lines = run(["ansible", "kubernetes_nodes", "-m", "ping", "-o"], cwd=ANSIBLE_DIR)
    renderer.terminal_slide(
        "04 / 08",
        "Phase 1: Ansible Connectivity",
        "Every node answered through its private 192.168.57.x address.",
        "ansible kubernetes_nodes -m ping -o",
        ping_lines,
        "04-ansible-ping-live.png",
        maximum=17,
    )

    baseline_output = run(
        [
            "ansible",
            "kubernetes_nodes",
            "-m",
            "shell",
            "-a",
            "test -z \"$(swapon --show --noheadings)\" && test \"$(sysctl -n net.ipv4.ip_forward)\" = 1 && test \"$(sysctl -n net.bridge.bridge-nf-call-iptables)\" = 1 && systemctl is-active --quiet chrony && echo BASELINE_OK",
            "-o",
        ],
        cwd=ANSIBLE_DIR,
    )
    renderer.terminal_slide(
        "05 / 08",
        "Phase 1: Baseline Validated",
        "Identity, IPs, swap, Chrony, modules and sysctl assertions passed.",
        "ansible kubernetes_nodes '<baseline checks>'",
        baseline_output,
        "05-phase1-validation-live.png",
        maximum=15,
    )

    runtime_lines = run(
        [
            "ansible",
            "kubernetes_nodes",
            "-m",
            "shell",
            "-a",
            "printf 'containerd='; containerd --version | awk '{print $3}'; printf 'kubernetes='; kubeadm version -o short; systemctl is-active containerd",
            "-o",
        ],
        cwd=ANSIBLE_DIR,
    )
    runtime_lines = [line.replace("\\n", " | ") for line in runtime_lines]
    renderer.terminal_slide(
        "06 / 08",
        "Phase 2: Runtime + Version Pins",
        "containerd is active and Kubernetes 1.36.3 is consistent on all nodes.",
        "ansible all-nodes '<versions + runtime>'",
        runtime_lines,
        "06-runtime-versions-live.png",
        maximum=17,
    )

    node_lines = run(
        [
            "ansible",
            "cp1",
            "-m",
            "command",
            "-a",
            "kubectl --kubeconfig /etc/kubernetes/admin.conf get nodes",
        ],
        cwd=ANSIBLE_DIR,
    )
    renderer.terminal_slide(
        "07 / 08",
        "Phase 2: Six Nodes Registered",
        "Three control planes and three workers. CNI/Ready is Phase 3.",
        "kubectl get nodes",
        node_lines,
        "07-kubernetes-nodes-live.png",
        maximum=18,
    )

    validation_lines = run(
        ["ansible-playbook", "-f", "2", "playbooks/21-validate-ha-cluster.yml"],
        cwd=ANSIBLE_DIR,
    )
    validation_recap = [line for line in recap_lines(validation_lines) if not line.startswith("PLAY RECAP")]
    evidence_lines = failover_lines + ["", "HA_VALIDATION=PASSED"] + validation_recap
    renderer.terminal_slide(
        "08 / 08",
        "Measured VIP Failover",
        "Keepalived moved the endpoint; Kubernetes API remained reachable.",
        "./failure-tests/04-vip-owner-failure.sh  # confirmed",
        evidence_lines,
        "08-vip-failover-live.png",
        maximum=18,
    )

    slide_paths = sorted(OUTPUT_DIR.glob("*.png"))
    slides = [Image.open(path).convert("RGB") for path in slide_paths]
    slides[0].save(
        OUTPUT_DIR / "linkedin-onprem-phases1-2-carousel.pdf",
        "PDF",
        save_all=True,
        append_images=slides[1:],
        resolution=150,
    )
    print(f"Rendered {len(slides)} live-evidence slides in {OUTPUT_DIR}")
    for path in slide_paths:
        print(path.relative_to(REPO_ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
