#!/usr/bin/env python3
"""Extract PrometheusRule CRDs and validate them with promtool when available."""

from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    import yaml
except ImportError as exc:
    print(f"PyYAML is required to parse PrometheusRule manifests: {exc}", file=sys.stderr)
    sys.exit(2)


def load_rule_groups(paths: list[Path]) -> list[dict]:
    groups: list[dict] = []
    for path in paths:
        with path.open(encoding="utf-8") as handle:
            for document in yaml.safe_load_all(handle):
                if not document:
                    continue
                if document.get("kind") == "PrometheusRule":
                    spec_groups = document.get("spec", {}).get("groups", [])
                    if not isinstance(spec_groups, list):
                        raise ValueError(f"{path}: PrometheusRule spec.groups must be a list")
                    groups.extend(spec_groups)
    return groups


def main() -> int:
    if len(sys.argv) < 2:
        print("usage: check-prometheus-rules.py <manifest.yaml> [manifest.yaml...]", file=sys.stderr)
        return 2

    paths = [Path(arg) for arg in sys.argv[1:]]
    missing = [str(path) for path in paths if not path.is_file()]
    if missing:
        print(f"missing rule files: {', '.join(missing)}", file=sys.stderr)
        return 1

    try:
        groups = load_rule_groups(paths)
    except Exception as exc:
        print(f"failed to parse rule files: {exc}", file=sys.stderr)
        return 1

    if not groups:
        print("no PrometheusRule groups found")
        return 0

    with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False, encoding="utf-8") as handle:
        yaml.safe_dump({"groups": groups}, handle, sort_keys=False)
        extracted_path = Path(handle.name)

    promtool = shutil.which("promtool")
    if not promtool:
        print(f"promtool not found; extracted {len(groups)} rule groups to {extracted_path}")
        return 0

    result = subprocess.run([promtool, "check", "rules", str(extracted_path)], check=False)
    extracted_path.unlink(missing_ok=True)
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())

