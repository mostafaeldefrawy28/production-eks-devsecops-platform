"""Local contract checks for fail-closed CI stage ordering and scanner exits."""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
GITLAB = yaml.safe_load((ROOT / "ci" / "gitlab-ci.yml").read_text())
JENKINS = (ROOT / "ci" / "Jenkinsfile").read_text()


def stage_position(job: str) -> int:
    return GITLAB["stages"].index(GITLAB[job]["stage"])


def fake_trivy_result(command: str) -> int:
    """A local scanner stub reports a violation iff the job requests failure."""
    with tempfile.TemporaryDirectory(prefix="ci-gate-test-") as directory:
        scanner = Path(directory) / "trivy"
        scanner.write_text(
            "#!/bin/sh\n"
            "for arg in \"$@\"; do\n"
            "  if [ \"$arg\" = '--exit-code' ]; then next=1; continue; fi\n"
            "  if [ \"${next:-0}\" = 1 ]; then exit \"$arg\"; fi\n"
            "done\n"
            "exit 0\n"
        )
        scanner.chmod(0o755)
        environment = os.environ.copy()
        environment["PATH"] = f"{directory}:{environment['PATH']}"
        result = subprocess.run(
            ["sh", "-c", command], cwd=directory, env=environment,
            capture_output=True, text=True, check=False,
        )
        return result.returncode


class GitLabGateTests(unittest.TestCase):
    def test_security_stages_precede_publish_and_promotion(self) -> None:
        for job in ("lint", "unit-test", "terraform-validate", "sonarqube", "trivy-filesystem", "trivy-image"):
            self.assertLess(stage_position(job), stage_position("docker-push"), job)
        self.assertLess(stage_position("docker-build"), stage_position("trivy-image"))
        self.assertLess(stage_position("trivy-image"), stage_position("docker-push"))
        self.assertLess(stage_position("docker-push"), stage_position("gitops-update"))
        self.assertEqual(GITLAB["docker-push"]["dependencies"], ["docker-build"])
        self.assertEqual(GITLAB["trivy-image"]["dependencies"], ["docker-build"])
        self.assertIn("--input platform-app-image.tar", GITLAB["trivy-image"]["script"][0])
        self.assertIn("docker save -o platform-app-image.tar", GITLAB["docker-build"]["script"][1])

    def test_vulnerability_violation_stops_scanner_job(self) -> None:
        for job in ("trivy-filesystem", "trivy-image"):
            command = GITLAB[job]["script"][0]
            self.assertEqual(fake_trivy_result(command), 1, job)
            self.assertEqual(fake_trivy_result(command.replace("--exit-code 1 ", "")), 0, job)

    def test_ecr_push_requires_manual_approval(self) -> None:
        push_rule = GITLAB["docker-push"]["rules"][0]
        self.assertIn('$CI_COMMIT_BRANCH == "main"', push_rule["if"])
        self.assertIn('$AWS_ACCOUNT_ID != ""', push_rule["if"])
        self.assertEqual(push_rule["when"], "manual")
        self.assertTrue(push_rule["allow_failure"])
        self.assertEqual(GITLAB["gitops-update"]["rules"][0]["when"], "manual")

    def test_quality_gate_and_missing_sonar_configuration(self) -> None:
        sonar = GITLAB["sonarqube"]
        self.assertFalse(sonar["allow_failure"])
        self.assertIn("-Dsonar.qualitygate.wait=true", sonar["script"][-1])
        self.assertIn("$CI_COMMIT_BRANCH == \"main\"", sonar["rules"][0]["if"])
        environment = os.environ.copy()
        environment.pop("SONAR_HOST_URL", None)
        environment.pop("SONAR_TOKEN", None)
        result = subprocess.run(
            ["sh", "-c", sonar["script"][0]], env=environment,
            capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(result.returncode, 0)

    def test_terraform_init_is_local_and_lockfile_readonly(self) -> None:
        command = GITLAB["terraform-validate"]["script"][0]
        self.assertIn("-backend=false", command)
        self.assertIn("-lockfile=readonly", command)
        self.assertIn("terraform/shared/ecr", command)
        self.assertNotIn("terraform apply", command)

    def test_yaml_lint_does_not_hide_failure_or_parse_raw_helm_templates(self) -> None:
        command = GITLAB["yaml-lint"]["script"][0]
        self.assertNotIn("|| true", command)
        self.assertIn("helm/platform-app/values*.yaml", command)
        self.assertNotIn("helm/ monitoring/", command)


class JenkinsGateTests(unittest.TestCase):
    def test_security_stages_precede_push(self) -> None:
        stages = (
            "Lint / Static Checks", "Terraform Static Validation", "SonarQube Quality Gate",
            "Trivy Filesystem Scan", "Docker Build", "Trivy Image Scan", "Push Image to ECR",
            "Update GitOps Values",
        )
        positions = [JENKINS.index(f"stage('{stage}')") for stage in stages]
        self.assertEqual(positions, sorted(positions))
        self.assertIn("waitForQualityGate abortPipeline: true", JENKINS)
        self.assertEqual(JENKINS.count("trivy image --exit-code 1"), 1)
        self.assertEqual(JENKINS.count("trivy fs --exit-code 1"), 1)
        self.assertIn("checkstyle:check", JENKINS)

    def test_checkstyle_fails_on_violations(self) -> None:
        tree = ET.parse(ROOT / "app" / "pom.xml")
        namespace = {"m": "http://maven.apache.org/POM/4.0.0"}
        plugin = next(
            item for item in tree.findall(".//m:plugin", namespace)
            if item.findtext("m:artifactId", namespaces=namespace) == "maven-checkstyle-plugin"
        )
        self.assertEqual(plugin.findtext("m:configuration/m:failOnViolation", namespaces=namespace), "true")
        self.assertEqual(plugin.findtext("m:configuration/m:violationSeverity", namespaces=namespace), "warning")
        self.assertEqual(plugin.findtext("m:configuration/m:maxAllowedViolations", namespaces=namespace), "0")


if __name__ == "__main__":
    unittest.main()
