#!/usr/bin/env python3
"""Extract PrometheusRule CRDs and validate them with promtool."""

from __future__ import annotations

import os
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
        if path == Path("-"):
            documents = list(yaml.safe_load_all(sys.stdin))
        else:
            with path.open(encoding="utf-8") as handle:
                documents = list(yaml.safe_load_all(handle))
        for document in documents:
            if not document:
                continue
            if not isinstance(document, dict):
                raise ValueError(f"{path}: expected a Kubernetes YAML object")
            if document.get("kind") == "PrometheusRule":
                spec_groups = document.get("spec", {}).get("groups", [])
                if not isinstance(spec_groups, list):
                    raise ValueError(f"{path}: PrometheusRule spec.groups must be a list")
                groups.extend(spec_groups)
    return groups


def main() -> int:
    arguments = sys.argv[1:]
    # The pinned upstream chart has four code-range recordings with one metric
    # name; their output labels appear disjoint by HTTP code. Use this mode
    # only for vendor syntax; our own rules retain fatal duplicate-rule linting.
    lint_mode = "fatal"
    if arguments[:1] == ["--lint=none"]:
        lint_mode = "none"
        arguments = arguments[1:]
    if not arguments:
        print("usage: check-prometheus-rules.py [--lint=none] <manifest.yaml|-> [manifest.yaml...]", file=sys.stderr)
        return 2

    paths = [Path(arg) for arg in arguments]
    if paths.count(Path("-")) > 1:
        print("stdin ('-') may be specified only once", file=sys.stderr)
        return 2
    missing = [str(path) for path in paths if path != Path("-") and not path.is_file()]
    if missing:
        print(f"missing rule files: {', '.join(missing)}", file=sys.stderr)
        return 1

    try:
        groups = load_rule_groups(paths)
    except Exception as exc:
        print(f"failed to parse rule files: {exc}", file=sys.stderr)
        return 1

    if not groups:
        print("no PrometheusRule groups found", file=sys.stderr)
        return 1

    promtool = os.environ.get("PROMTOOL_BIN") or shutil.which("promtool")
    if not promtool or not Path(promtool).is_file() or not os.access(promtool, os.X_OK):
        print("promtool not found or not executable; rule syntax was not validated", file=sys.stderr)
        return 2

    with tempfile.NamedTemporaryFile("w", suffix=".yaml", delete=False, encoding="utf-8") as handle:
        yaml.safe_dump({"groups": groups}, handle, sort_keys=False)
        extracted_path = Path(handle.name)

    try:
        result = subprocess.run(
            [promtool, "check", "rules", "--lint-fatal" if lint_mode == "fatal" else "--lint=none", str(extracted_path)],
            check=False,
        )
        return result.returncode
    finally:
        extracted_path.unlink(missing_ok=True)


if __name__ == "__main__":
    sys.exit(main())

