#!/usr/bin/env python3
"""Render a LinkedIn carousel from real repository data and command output."""

from __future__ import annotations

import os
import subprocess
import textwrap
from pathlib import Path

import yaml
from PIL import Image, ImageDraw, ImageFont


ONPREM_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ONPREM_ROOT.parent
OUTPUT_DIR = REPO_ROOT / "screenshots" / "onprem" / "linkedin-part1"
WIDTH, HEIGHT = 1080, 1350

BACKGROUND = "#07111f"
PANEL = "#101d2e"
PANEL_ALT = "#13243a"
WHITE = "#f4f7fb"
MUTED = "#9fb0c7"
GREEN = "#45d483"
CYAN = "#3cc8ff"
PURPLE = "#9b7bff"
ORANGE = "#ffad5c"
RED = "#ff6b7a"

FONT_REGULAR = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONT_MONO_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"


def font(size: int, *, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    path = FONT_MONO_BOLD if mono and bold else FONT_MONO if mono else FONT_BOLD if bold else FONT_REGULAR
    return ImageFont.truetype(path, size)


def canvas() -> tuple[Image.Image, ImageDraw.ImageDraw]:
    image = Image.new("RGB", (WIDTH, HEIGHT), BACKGROUND)
    draw = ImageDraw.Draw(image)
    for x in range(0, WIDTH, 54):
        draw.line((x, 0, x, HEIGHT), fill="#0a1828", width=1)
    for y in range(0, HEIGHT, 54):
        draw.line((0, y, WIDTH, y), fill="#0a1828", width=1)
    draw.ellipse((-180, -260, 510, 430), fill="#0b2740")
    draw.ellipse((760, 1060, 1280, 1580), fill="#171c46")
    return image, draw


def header(draw: ImageDraw.ImageDraw, number: str, title: str, subtitle: str) -> None:
    draw.rounded_rectangle((64, 56, 194, 100), radius=20, fill=CYAN)
    draw.text((84, 65), number, font=font(22, bold=True), fill=BACKGROUND)
    draw.text((64, 133), title, font=font(48, bold=True), fill=WHITE)
    draw.multiline_text((64, 202), subtitle, font=font(24), fill=MUTED, spacing=8)


def footer(draw: ImageDraw.ImageDraw, label: str = "STATIC EVIDENCE") -> None:
    draw.text((64, 1284), "Production-Style On-Prem HA Kubernetes", font=font(18, bold=True), fill=MUTED)
    right = f"{label}  |  2026-08-14"
    box = draw.textbbox((0, 0), right, font=font(16, mono=True))
    draw.text((WIDTH - 64 - (box[2] - box[0]), 1286), right, font=font(16, mono=True), fill=CYAN)


def card(draw: ImageDraw.ImageDraw, bounds: tuple[int, int, int, int], *, fill: str = PANEL) -> None:
    draw.rounded_rectangle(bounds, radius=24, fill=fill, outline="#243a55", width=2)


def fit_lines(lines: list[str], width_chars: int = 66, maximum: int = 25) -> list[str]:
    output: list[str] = []
    for line in lines:
        wrapped = textwrap.wrap(line, width=width_chars, replace_whitespace=False, drop_whitespace=False) or [""]
        output.extend(wrapped)
        if len(output) >= maximum:
            break
    if len(output) > maximum:
        output = output[:maximum]
    return output


def terminal(
    draw: ImageDraw.ImageDraw,
    command: str,
    lines: list[str],
    *,
    top: int = 325,
    bottom: int = 1215,
    maximum: int = 27,
) -> None:
    card(draw, (54, top, WIDTH - 54, bottom), fill="#0c1726")
    draw.ellipse((83, top + 28, 101, top + 46), fill=RED)
    draw.ellipse((112, top + 28, 130, top + 46), fill=ORANGE)
    draw.ellipse((141, top + 28, 159, top + 46), fill=GREEN)
    draw.text((82, top + 78), "$", font=font(23, bold=True, mono=True), fill=GREEN)
    draw.text((113, top + 78), command, font=font(22, mono=True), fill=WHITE)
    y = top + 133
    for line in fit_lines(lines, maximum=maximum):
        color = GREEN if any(token in line for token in ("_OK", "SUCCESS", "passed", "FOUND")) else MUTED
        draw.text((82, y), line, font=font(21, mono=True), fill=color)
        y += 31


def save(image: Image.Image, name: str) -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    image.save(OUTPUT_DIR / name, "PNG", optimize=True)


def run(command: list[str], *, cwd: Path = REPO_ROOT) -> list[str]:
    environment = os.environ.copy()
    temporary_ansible = Path("/tmp/onprem-ansible-validation/bin")
    if temporary_ansible.is_dir():
        environment["PATH"] = f"{temporary_ansible}:{environment['PATH']}"
    result = subprocess.run(command, cwd=cwd, env=environment, text=True, capture_output=True, check=False)
    output = (result.stdout + result.stderr).strip().splitlines()
    if result.returncode:
        output.append(f"COMMAND_EXIT={result.returncode}")
    return output


def cover_slide() -> None:
    image, draw = canvas()
    draw.rounded_rectangle((64, 64, 340, 110), radius=22, fill=GREEN)
    draw.text((88, 73), "PROJECT EXTENSION", font=font(20, bold=True), fill=BACKGROUND)
    draw.text((64, 174), "From DevOps Platform", font=font(52, bold=True), fill=WHITE)
    draw.text((64, 240), "to Platform Engineering + SRE", font=font(45, bold=True), fill=CYAN)
    draw.multiline_text(
        (64, 330),
        "A second, self-managed Kubernetes track\ninside the existing EKS repository.",
        font=font(28),
        fill=MUTED,
        spacing=10,
    )
    card(draw, (64, 500, 1016, 685))
    draw.text((104, 540), "EKS PLATFORM", font=font(25, bold=True), fill=CYAN)
    draw.text((104, 588), "Cloud / Managed Kubernetes", font=font(29), fill=WHITE)
    draw.text((690, 567), "KNOWN-GOOD", font=font(19, bold=True), fill=GREEN)
    card(draw, (64, 720, 1016, 905), fill=PANEL_ALT)
    draw.text((104, 760), "ON-PREM HA PLATFORM", font=font(25, bold=True), fill=PURPLE)
    draw.text((104, 808), "Self-Managed Kubernetes", font=font(29), fill=WHITE)
    draw.text((748, 787), "NEW TRACK", font=font(19, bold=True), fill=ORANGE)
    draw.text((64, 1000), "Build -> Deploy -> Observe -> Break", font=font(28, bold=True, mono=True), fill=WHITE)
    draw.text((64, 1050), "Detect -> Failover -> Recover -> Restore", font=font(27, bold=True, mono=True), fill=GREEN)
    footer(draw, "ENGINEERING STORY")
    save(image, "01-cover.png")


def architecture_slide(config: dict) -> None:
    image, draw = canvas()
    header(draw, "02 / 07", "Highly Available API", "One stable endpoint. Three control-plane backends.")
    card(draw, (340, 310, 740, 415), fill="#15324a")
    draw.text((446, 340), "kubectl / kubeadm", font=font(25, bold=True), fill=WHITE)
    draw.line((540, 416, 540, 478), fill=CYAN, width=5)
    draw.polygon(((530, 466), (550, 466), (540, 485)), fill=CYAN)
    card(draw, (270, 485, 810, 610), fill="#183451")
    draw.text((363, 515), f"VIP  {config['api_vip']}:{config['api_port']}", font=font(28, bold=True, mono=True), fill=CYAN)
    draw.text((380, 563), "Keepalived + HAProxy", font=font(23), fill=MUTED)
    backend_y = 800
    centers = (210, 540, 870)
    control_planes = [node for node in config["nodes"] if node["role"] == "control_plane"]
    for center, node in zip(centers, control_planes):
        draw.line((540, 610, center, 740), fill=PURPLE, width=4)
        card(draw, (center - 130, backend_y - 60, center + 130, backend_y + 100), fill=PANEL_ALT)
        draw.text((center - 41, backend_y - 28), node["name"], font=font(29, bold=True), fill=WHITE)
        draw.text((center - 105, backend_y + 18), node["ip"], font=font(20, mono=True), fill=MUTED)
        draw.text(
            (center - 63, backend_y + 55),
            f":{config['kubernetes']['local_api_backend_port']}",
            font=font(22, bold=True, mono=True),
            fill=GREEN,
        )
    draw.text((64, 1010), "Why it matters", font=font(28, bold=True), fill=ORANGE)
    draw.multiline_text(
        (64, 1065),
        "No client depends on cp1 directly.\nKeepalived moves the VIP between control planes.\nHAProxy removes unhealthy API backends from rotation.",
        font=font(25),
        fill=WHITE,
        spacing=12,
    )
    footer(draw, "CONFIGURED ARCHITECTURE")
    save(image, "02-ha-architecture.png")


def resource_slide(config: dict) -> None:
    image, draw = canvas()
    header(draw, "03 / 07", "Resource-Aware Lab", "HA topology without oversized workstation requirements.")
    lite = config["profiles"]["lite"]
    cards = [
        ("CONTROL PLANES", "3 x 2048 MiB", "2 vCPU each", CYAN),
        ("WORKERS", "3 x 1024 MiB", "1 vCPU each", PURPLE),
        ("TOTAL GUEST RAM", "9 GiB", "six-node topology", GREEN),
        ("HOST PREFLIGHT", "12 GiB RAM", f"{lite['minimum_free_disk_gb']} GiB free disk", ORANGE),
    ]
    positions = ((64, 330), (555, 330), (64, 590), (555, 590))
    for (label, value, detail, color), (x, y) in zip(cards, positions):
        card(draw, (x, y, x + 461, y + 210), fill=PANEL_ALT)
        draw.text((x + 30, y + 30), label, font=font(19, bold=True), fill=color)
        draw.text((x + 30, y + 80), value, font=font(34, bold=True, mono=True), fill=WHITE)
        draw.text((x + 30, y + 142), detail, font=font(22), fill=MUTED)
    draw.text((64, 895), "Guardrail", font=font(27, bold=True), fill=RED)
    draw.multiline_text(
        (64, 945),
        "Control planes stay at 2 GiB / 2 vCPU. Heavy add-ons\n(Longhorn, Harbor, Observability) are introduced and\nmeasured in separate phases instead of all at once.",
        font=font(25),
        fill=WHITE,
        spacing=12,
    )
    draw.text((64, 1145), f"Source: config/lab.yml  |  profile={config['default_profile']}", font=font(20, mono=True), fill=MUTED)
    footer(draw, "REPOSITORY CONFIG")
    save(image, "03-resource-profile.png")


def terminal_slide(number: str, title: str, subtitle: str, command: str, lines: list[str], filename: str, maximum: int = 27) -> None:
    image, draw = canvas()
    header(draw, number, title, subtitle)
    terminal(draw, command, lines, maximum=maximum)
    footer(draw)
    save(image, filename)


def main() -> int:
    config = yaml.safe_load((ONPREM_ROOT / "config" / "lab.yml").read_text(encoding="utf-8"))
    cover_slide()
    architecture_slide(config)
    resource_slide(config)

    tree_lines = run(["find", "onprem", "-maxdepth", "2", "-type", "f"], cwd=REPO_ROOT)
    tree_lines = sorted(tree_lines)[:14]
    terminal_slide(
        "04 / 07",
        "A Separate Platform Track",
        "The AWS/EKS baseline remains isolated and runnable.",
        "find onprem -maxdepth 2 -type f | sort | head -n 14",
        tree_lines,
        "04-repository-structure.png",
        maximum=24,
    )

    version_lines = [
        line
        for line in (ONPREM_ROOT / "versions.env").read_text(encoding="utf-8").splitlines()
        if line and not line.startswith("#")
    ]
    terminal_slide(
        "05 / 07",
        "Central Version Pinning",
        "Reproducible installs and deliberate upgrades.",
        "sed -n '1,20p' onprem/versions.env",
        version_lines,
        "05-version-pins.png",
        maximum=20,
    )

    inventory_lines = run(
        ["ansible-inventory", "--graph"],
        cwd=ONPREM_ROOT / "ansible",
    )
    terminal_slide(
        "06 / 07",
        "Six-Node Inventory",
        "Three control planes. Three workers. One automation target.",
        "cd onprem/ansible && ansible-inventory --graph",
        inventory_lines,
        "06-ansible-inventory.png",
        maximum=25,
    )

    validation_lines = run(["python3", "onprem/scripts/validate_static.py"], cwd=REPO_ROOT)
    validation_lines = [
        line
        for line in validation_lines
        if any(token in line for token in ("TOPOLOGY_OK", "INVENTORY_OK", "BOUNDARY_OK", "PHASE2_OK", "VAGRANTFILE_OK", "passed"))
    ]
    validation_lines.extend(
        [
            "",
            "LIVE STATUS: NOT CLAIMED",
            "Next evidence: vagrant status + kubectl nodes + VIP failover",
        ]
    )
    terminal_slide(
        "07 / 07",
        "Validated Automation",
        "Static proof today. Live failure evidence is the next milestone.",
        "python3 onprem/scripts/validate_static.py | rg '_OK|passed'",
        validation_lines,
        "07-static-validation.png",
        maximum=18,
    )

    slides = [Image.open(path).convert("RGB") for path in sorted(OUTPUT_DIR.glob("*.png"))]
    slides[0].save(
        OUTPUT_DIR / "linkedin-onprem-part1-carousel.pdf",
        "PDF",
        save_all=True,
        append_images=slides[1:],
        resolution=150,
    )

    print(f"Rendered 7 LinkedIn carousel images and one PDF in {OUTPUT_DIR}")
    for path in sorted(OUTPUT_DIR.glob("*.png")):
        print(path.relative_to(REPO_ROOT))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
