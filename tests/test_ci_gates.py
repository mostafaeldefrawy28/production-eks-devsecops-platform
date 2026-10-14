"""Local contract checks for fail-closed CI stage ordering and scanner exits."""

from __future__ import annotations

import os
import re
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parents[1]
ROOT_CI = yaml.safe_load((ROOT / ".gitlab-ci.yml").read_text())
GITLAB = yaml.safe_load((ROOT / "ci" / "gitlab-ci.yml").read_text())
JENKINS = (ROOT / "ci" / "Jenkinsfile").read_text()
RELEASE_JOBS = ("docker-build", "trivy-image", "docker-push", "gitops-update")
VALIDATION_JOBS = (
    "lint", "yaml-lint", "monitoring-rules-validate", "unit-test",
    "terraform-validate", "package", "trivy-filesystem", "helm-validate",
    "monitoring-helm-validate", "prometheus-rules-test",
)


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


def mock_rule_matches(expression: str, variables: dict[str, str]) -> bool:
    """Evaluate only the rule syntax used here; this is not a GitLab CI emulator."""
    for clause in expression.split(" && "):
        regex_match = re.fullmatch(r"\$(\w+) =~ /(.+)/", clause)
        equality_match = re.fullmatch(r'\$(\w+) == "([^"]*)"', clause)
        if regex_match:
            name, pattern = regex_match.groups()
            if re.search(pattern, variables.get(name, "")) is None:
                return False
        elif equality_match:
            name, expected = equality_match.groups()
            if variables.get(name, "") != expected:
                return False
        elif re.fullmatch(r"\$\w+", clause):
            if not variables.get(clause[1:], ""):
                return False
        else:
            raise AssertionError(f"Unsupported mock rule: {clause}")
    return True


def mock_rule_when(rules: list[dict[str, str]], variables: dict[str, str]) -> str:
    """Return the first matching YAML rule's when value for local negative tests."""
    for rule in rules:
        if "if" not in rule or mock_rule_matches(rule["if"], variables):
            return rule.get("when", "on_success")
    return "never"


def mock_job_enabled(job: str, variables: dict[str, str]) -> bool:
    return mock_rule_when(GITLAB[job]["rules"], variables) != "never"


def mock_can_start(job: str, variables: dict[str, str], statuses: dict[str, str]) -> bool:
    """Approximate stage/needs gating with injected statuses; no jobs are executed."""
    if not mock_job_enabled(job, variables):
        return False
    needs = GITLAB[job].get("needs")
    if needs is not None:
        return all(statuses.get(need["job"]) == "success" for need in needs)
    for predecessor in VALIDATION_JOBS + RELEASE_JOBS:
        if predecessor == job or not mock_job_enabled(predecessor, variables):
            continue
        if stage_position(predecessor) < stage_position(job):
            if statuses.get(predecessor) != "success":
                return False
    return True


def release_context(**overrides: str) -> dict[str, str]:
    context = {
        "CI_PIPELINE_SOURCE": "push",
        "CI_COMMIT_TAG": "release-v1.2.3",
        "CI_COMMIT_REF_PROTECTED": "true",
        "CI_COMMIT_BRANCH": "",
        "CI_OPEN_MERGE_REQUESTS": "",
    }
    context.update(overrides)
    return context


class GitLabGateTests(unittest.TestCase):
    def test_security_stages_precede_publish_and_promotion(self) -> None:
        for job in VALIDATION_JOBS + ("sonarqube", "trivy-image"):
            self.assertLess(stage_position(job), stage_position("docker-push"), job)
        self.assertLess(stage_position("docker-build"), stage_position("trivy-image"))
        self.assertLess(stage_position("trivy-image"), stage_position("docker-push"))
        self.assertLess(stage_position("docker-push"), stage_position("gitops-update"))
        self.assertEqual(GITLAB["docker-push"]["dependencies"], ["docker-build"])
        self.assertEqual(GITLAB["trivy-image"]["dependencies"], ["docker-build"])
        self.assertIn("--input platform-app-image.tar", GITLAB["trivy-image"]["script"][1])
        self.assertIn("docker save -o platform-app-image.tar", GITLAB["docker-build"]["script"][0])
        self.assertIn("sha256sum -c platform-app-image.tar.sha256", GITLAB["trivy-image"]["script"][0])
        self.assertIn("sha256sum -c platform-app-image.tar.sha256", GITLAB["docker-push"]["script"][0])
        self.assertEqual(GITLAB["gitops-update"]["needs"], [{"job": "docker-push", "artifacts": True}])

    def test_vulnerability_violation_stops_scanner_job(self) -> None:
        for job in ("trivy-filesystem", "trivy-image"):
            command = GITLAB[job]["script"][-1]
            self.assertEqual(fake_trivy_result(command), 1, job)
            self.assertEqual(fake_trivy_result(command.replace("--exit-code 1 ", "")), 0, job)

    def test_ecr_push_requires_manual_approval(self) -> None:
        push_rule = GITLAB["docker-push"]["rules"][0]
        self.assertIn("$CI_COMMIT_TAG =~ /^release-v", push_rule["if"])
        self.assertIn('$CI_COMMIT_REF_PROTECTED == "true"', push_rule["if"])
        self.assertEqual(push_rule["when"], "manual")
        self.assertFalse(push_rule["allow_failure"])
        self.assertIn("manual_confirmation", GITLAB["docker-push"])
        self.assertEqual(GITLAB["docker-push"]["environment"], {"name": "release/$TARGET_ENV", "action": "prepare"})
        self.assertEqual(GITLAB["gitops-update"]["rules"][0]["when"], "manual")
        self.assertFalse(GITLAB["gitops-update"]["rules"][0]["allow_failure"])
        self.assertIn("manual_confirmation", GITLAB["gitops-update"])
        self.assertEqual(GITLAB["gitops-update"]["environment"], {"name": "release/$TARGET_ENV", "action": "prepare"})

    def test_quality_gate_and_missing_sonar_configuration(self) -> None:
        sonar = GITLAB["sonarqube"]
        self.assertFalse(sonar["allow_failure"])
        self.assertIn("-Dsonar.qualitygate.wait=true", sonar["script"][-1])
        self.assertTrue(any('$CI_COMMIT_BRANCH == "main"' in rule.get("if", "") for rule in sonar["rules"]))
        main = release_context(CI_COMMIT_TAG="", CI_COMMIT_BRANCH="main")
        self.assertFalse(mock_job_enabled("sonarqube", main))
        self.assertTrue(mock_job_enabled("sonarqube-availability", main))
        self.assertTrue(mock_job_enabled("sonarqube", {**main, "SONAR_HOST_URL": "configured"}))
        self.assertTrue(mock_job_enabled("sonarqube", {**main, "SONAR_TOKEN": "configured"}))
        self.assertTrue(mock_job_enabled("sonarqube", release_context()))
        self.assertFalse(mock_job_enabled("sonarqube-availability", release_context()))
        availability = GITLAB["sonarqube-availability"]["script"][0]
        self.assertIn("NOT CONFIGURED", availability)
        environment = os.environ.copy()
        environment.pop("SONAR_HOST_URL", None)
        environment.pop("SONAR_TOKEN", None)
        unconfigured = subprocess.run(
            ["sh", "-c", availability], env=environment,
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(unconfigured.returncode, 0)
        self.assertIn("NOT CONFIGURED", unconfigured.stdout)
        result = subprocess.run(
            ["sh", "-c", sonar["script"][0]], env=environment,
            capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(result.returncode, 0)
        environment["SONAR_HOST_URL"] = "http://sonar.invalid"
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

    def test_local_registry_smoke_has_inter_service_dns(self) -> None:
        job = GITLAB["localstack-image-pipeline"]
        self.assertEqual(job["variables"]["FF_NETWORK_PER_BUILD"], "true")
        self.assertEqual(job["variables"]["DOCKER_HOST"], "tcp://docker:2375")
        self.assertEqual(job["variables"]["LOCALSTACK_REGISTRY"], "registry:5000")
        dind = next(service for service in job["services"] if service["name"].endswith("-dind"))
        self.assertIn("--dns=127.0.0.11", dind["command"])
        self.assertIn("--insecure-registry=registry:5000", dind["command"])
        self.assertEqual(job["rules"][0]["when"], "manual")
        self.assertTrue(job["rules"][0]["allow_failure"])
        test_branch = release_context(
            CI_COMMIT_TAG="", CI_COMMIT_BRANCH="fix/ci-local-registry-dns",
            CI_COMMIT_REF_PROTECTED="false",
        )
        self.assertEqual(mock_rule_when(job["rules"], test_branch), "manual")
        self.assertEqual(
            mock_rule_when(job["rules"], {**test_branch, "CI_PIPELINE_SOURCE": "merge_request_event"}),
            "never",
        )
        self.assertEqual(
            mock_rule_when(job["rules"], {**test_branch, "CI_COMMIT_BRANCH": "other-branch"}),
            "never",
        )

    def test_yaml_lint_does_not_hide_failure_or_parse_raw_helm_templates(self) -> None:
        command = GITLAB["yaml-lint"]["script"][0]
        self.assertNotIn("|| true", command)
        self.assertIn("helm/platform-app/values*.yaml", command)
        self.assertNotIn("helm/ monitoring/", command)
        self.assertTrue(all("|| true" not in command for command in GITLAB["monitoring-helm-validate"]["before_script"]))

    def test_default_main_and_mr_validation_cannot_release(self) -> None:
        for context in (
            release_context(CI_COMMIT_TAG="", CI_COMMIT_BRANCH="phase8/p0-p1-review", CI_COMMIT_REF_PROTECTED="false"),
            release_context(CI_COMMIT_TAG="", CI_COMMIT_BRANCH="main"),
            release_context(CI_PIPELINE_SOURCE="merge_request_event", CI_COMMIT_TAG="", CI_COMMIT_BRANCH=""),
        ):
            self.assertNotEqual(mock_rule_when(ROOT_CI["workflow"]["rules"], context), "never")
            for job in VALIDATION_JOBS:
                self.assertTrue(mock_job_enabled(job, context), (job, context))
            for job in RELEASE_JOBS:
                self.assertFalse(mock_job_enabled(job, context), (job, context))
        self.assertFalse(mock_job_enabled("sonarqube", release_context(CI_COMMIT_TAG="", CI_COMMIT_BRANCH="main")))
        self.assertTrue(mock_job_enabled("sonarqube-availability", release_context(CI_COMMIT_TAG="", CI_COMMIT_BRANCH="main")))

    def test_untrusted_or_user_flagged_release_is_denied(self) -> None:
        contexts = (
            release_context(CI_COMMIT_REF_PROTECTED="false"),
            release_context(CI_PIPELINE_SOURCE="merge_request_event"),
            release_context(CI_COMMIT_TAG="release-v1.2.3-unsafe"),
            release_context(CI_COMMIT_TAG="", CI_COMMIT_BRANCH="main", ENABLE_RELEASE="true"),
        )
        for context in contexts:
            for job in RELEASE_JOBS:
                self.assertFalse(mock_job_enabled(job, context), (job, context))
        self.assertEqual(mock_rule_when(ROOT_CI["workflow"]["rules"], contexts[0]), "never")

    def test_protected_tag_release_requires_successful_gates(self) -> None:
        context = release_context()
        self.assertNotEqual(mock_rule_when(ROOT_CI["workflow"]["rules"], context), "never")
        self.assertTrue(all(mock_job_enabled(job, context) for job in VALIDATION_JOBS + RELEASE_JOBS))
        self.assertTrue(mock_job_enabled("sonarqube", context))
        statuses = {job: "success" for job in VALIDATION_JOBS + RELEASE_JOBS}
        statuses["sonarqube"] = "success"
        self.assertTrue(mock_can_start("gitops-update", context, statuses))
        for bad_status in ("manual", "skipped", "failed"):
            statuses["docker-push"] = bad_status
            self.assertFalse(mock_can_start("gitops-update", context, statuses))
        statuses["docker-push"] = "success"
        statuses["trivy-image"] = "failed"
        self.assertFalse(mock_can_start("docker-push", context, statuses))

    def test_missing_or_changed_image_artifact_fails_checksum(self) -> None:
        with tempfile.TemporaryDirectory(prefix="ci-artifact-test-") as directory:
            image = Path(directory) / "platform-app-image.tar"
            checksum = Path(directory) / "platform-app-image.tar.sha256"
            image.write_bytes(b"mock-image-artifact")
            digest = subprocess.run(["sha256sum", image.name], cwd=directory, capture_output=True, text=True, check=True)
            checksum.write_text(digest.stdout)
            command = GITLAB["trivy-image"]["script"][0].split()
            self.assertEqual(subprocess.run(command, cwd=directory, capture_output=True, check=False).returncode, 0)
            image.write_bytes(b"changed-artifact")
            self.assertNotEqual(subprocess.run(command, cwd=directory, capture_output=True, check=False).returncode, 0)
            image.unlink()
            self.assertNotEqual(subprocess.run(command, cwd=directory, capture_output=True, check=False).returncode, 0)

    def test_missing_release_credentials_fail_before_network_commands(self) -> None:
        push_script = GITLAB["docker-push"]["script"][0]
        environment = os.environ.copy()
        for name in ("AWS_ACCOUNT_ID", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY"):
            environment.pop(name, None)
        preflight = "\n".join(push_script.splitlines()[:2])
        result = subprocess.run(["sh", "-c", preflight], env=environment, capture_output=True, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertLess(push_script.index("Missing release credentials"), push_script.index("aws ecr get-login-password"))
        gitops_script = GITLAB["gitops-update"]["script"][0]
        environment.pop("GITLAB_TOKEN", None)
        environment["TARGET_ENV"] = "dev"
        result = subprocess.run(["sh", "-c", "\n".join(gitops_script.splitlines()[:3])], env=environment, capture_output=True, check=False)
        self.assertNotEqual(result.returncode, 0)

    def test_gitops_proposes_draft_mr_without_main_push(self) -> None:
        script = GITLAB["gitops-update"]["script"][0]
        self.assertIn("test \"${PUBLISHED_IMAGE_URI:-}\" = \"${IMAGE_URI}\"", script)
        self.assertIn("git merge-base --is-ancestor", script)
        self.assertIn("HEAD:refs/heads/${PROMOTION_BRANCH}", script)
        self.assertIn("-o merge_request.create -o merge_request.target=main", script)
        self.assertIn("merge_request.title=Draft:", script)
        self.assertNotIn("${GITLAB_TOKEN}@", script)
        self.assertNotIn("HEAD:${CI_COMMIT_BRANCH}", script)
        self.assertNotIn("HEAD:main", script)
        push_script = GITLAB["docker-push"]["script"][0]
        self.assertLess(push_script.index("git merge-base --is-ancestor"), push_script.index("aws ecr get-login-password"))

    def test_release_shell_blocks_have_valid_posix_syntax(self) -> None:
        for job in ("docker-build", "docker-push", "gitops-update"):
            result = subprocess.run(
                ["sh", "-n"], input=GITLAB[job]["script"][0],
                text=True, capture_output=True, check=False,
            )
            self.assertEqual(result.returncode, 0, (job, result.stderr))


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
