import json
import os
import shutil
import subprocess
import tempfile
import tomllib
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


class BootstrapTaskTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        binaries = self.root / "bin"
        binaries.mkdir()
        for node in range(1, 7):
            role = "controlplane" if node <= 3 else "workers"
            path = self.root / "talos" / "nodes" / role
            path.mkdir(parents=True, exist_ok=True)
            (path / f"k8s{node:02}.yaml.j2").touch()
        self.calls = self.root / "calls"
        self.env = os.environ | {
            "PATH": str(binaries) + os.pathsep + os.environ["PATH"],
            "MISE_MONOREPO_ROOT": str(self.root),
            "MISE_TASK_NAME": "test",
            "TEST_CALLS": str(self.calls),
        }
        helper = """#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
name = Path(sys.argv[0]).name
args = sys.argv[1:]
with open(os.environ["TEST_CALLS"], "a") as f:
    f.write(json.dumps([name, *args]) + "\\n")
if name == "talosctl":
    if args == ["config", "info", "-o", "yaml"]:
        print(json.dumps({"endpoints": ["192.168.42.51", "192.168.42.52"],
                          "nodes": ["192.168.42.51"]}))
    elif args[-1] == "bootstrap":
        print(os.environ.get("TEST_BOOTSTRAP_OUTPUT", ""))
        sys.exit(int(os.environ.get("TEST_BOOTSTRAP_STATUS", "0")))
    else:
        sys.exit(99)
elif name == "mise":
    if "//talos:apply-node" in args:
        if os.environ.get("TEST_APPLY_FAIL") in args:
            print(os.environ.get("TEST_APPLY_OUTPUT", "render failed"))
            sys.exit(1)
elif name == "curl":
    print(os.environ.get("TEST_HTTP_CODE", "200"), end="")
elif name == "kubectl":
    sys.exit(int(os.environ.get("TEST_KUBECTL_STATUS", "0")))
elif name == "kustomize":
    print("partial output")
    sys.exit(1)
elif name != "sleep":
    sys.exit(99)
"""
        for name in ("talosctl", "mise", "curl", "kubectl", "sleep", "kustomize"):
            path = binaries / name
            path.write_text(helper)
            path.chmod(0o700)
        self.tasks = tomllib.loads((ROOT / "bootstrap/mise.toml").read_text())["tasks"]

    def run_stage(self, name, **env):
        return subprocess.run(
            ["bash", "-euo", "pipefail", "-c", self.tasks[name]["run"]],
            env=self.env | env,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def recorded(self, command):
        return [
            call
            for line in self.calls.read_text().splitlines()
            if (call := json.loads(line))[0] == command
        ]

    def test_nodes_uses_all_declared_roles_not_client_default_targets(self):
        result = self.run_stage("nodes")
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = [c for c in self.recorded("mise") if "//talos:apply-node" in c]
        self.assertEqual([c[-2] for c in calls], [f"k8s{n:02}" for n in range(1, 7)])
        self.assertTrue(all(c[-1] == "--insecure" for c in calls))

    def test_nodes_skip_only_certificate_required_and_propagate_other_failures(self):
        result = self.run_stage(
            "nodes", TEST_APPLY_FAIL="k8s01", TEST_APPLY_OUTPUT="certificate required"
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.calls.unlink()
        result = self.run_stage("nodes", TEST_APPLY_FAIL="k8s01")
        self.assertNotEqual(result.returncode, 0)
        calls = self.recorded("mise")
        self.assertTrue(any("fatal" in c and "render failed" in c for c in calls))
        self.assertEqual(sum("//talos:apply-node" in c for c in calls), 1)

    def test_bootstrap_success_and_already_exists_do_not_loop(self):
        for status, output in (("0", ""), ("1", "rpc error: code = AlreadyExists")):
            with self.subTest(status=status):
                result = self.run_stage(
                    "k8s", TEST_BOOTSTRAP_STATUS=status, TEST_BOOTSTRAP_OUTPUT=output
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(sum(c[-1] == "bootstrap" for c in self.recorded("talosctl")), 1)
                self.assertFalse(self.recorded("sleep"))
                self.calls.unlink()

    def test_bootstrap_failure_is_reported_without_infinite_retries(self):
        result = self.run_stage(
            "k8s", TEST_BOOTSTRAP_STATUS="1", TEST_BOOTSTRAP_OUTPUT="permission denied"
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(any("fatal" in c and "permission denied" in c for c in self.recorded("mise")))
        self.assertFalse(self.recorded("sleep"))

    def test_api_readiness_checks_controlplane_endpoints_and_times_out(self):
        result = self.run_stage("api-ready")
        self.assertEqual(result.returncode, 0, result.stderr)
        urls = [c[-1] for c in self.recorded("curl")]
        self.assertEqual(
            urls,
            ["https://192.168.42.51:6443/readyz", "https://192.168.42.52:6443/readyz"],
        )
        self.calls.unlink()
        result = self.run_stage("api-ready", TEST_HTTP_CODE="503")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(self.recorded("curl")), 60)
        self.assertTrue(any("fatal" in c for c in self.recorded("mise")))

    def test_registration_waits_for_every_declared_node_and_propagates_timeout(self):
        result = self.run_stage("nodes-ready")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            [c[-2] for c in self.recorded("kubectl")],
            [f"node/k8s{n:02}" for n in range(1, 7)],
        )
        self.calls.unlink()
        result = self.run_stage("nodes-ready", TEST_KUBECTL_STATUS="1")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len(self.recorded("kubectl")), 1)

    def test_base_never_applies_partial_output_from_a_failed_producer(self):
        result = self.run_stage("base")
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.recorded("kubectl"))
        self.assertTrue(any("fatal" in c for c in self.recorded("mise")))


@unittest.skipUnless(shutil.which("mise"), "mise is required")
class AzureTemplateTaskTests(unittest.TestCase):
    def test_root_template_resolves_azure_from_any_project_and_fails_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            vault = root / "keyvault-kube"
            vault.mkdir()
            secret = vault / "test.json"
            secret.write_text(json.dumps({"TOKEN": "dummy-value"}))
            template = root / "example.yaml.j2"
            template.write_text('name: "{{ node }}"\ntoken: azkv://keyvault-kube/test#TOKEN\n')
            for cwd in (ROOT, ROOT / "bootstrap"):
                with self.subTest(cwd=cwd):
                    result = subprocess.run(
                        ["mise", "run", "//:template", str(template), "-D", "node=node with spaces"],
                        cwd=cwd,
                        env=os.environ | {"AKV_LOCAL_DIR": str(root)},
                        capture_output=True,
                        text=True,
                        timeout=30,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, 'name: "node with spaces"\ntoken: dummy-value')
            secret.write_text("invalid-json-do-not-print")
            result = subprocess.run(
                ["mise", "run", "//:template", str(template), "-D", "node=test"],
                cwd=ROOT,
                env=os.environ | {"AKV_LOCAL_DIR": str(root)},
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            self.assertNotIn("invalid-json-do-not-print", result.stderr)

            secret.write_text(json.dumps({"TOKEN": "dummy-value"}))
            template.write_text("partial manifest\n{{ undefined_variable }}")
            result = subprocess.run(
                ["mise", "run", "//:template", str(template)],
                cwd=ROOT,
                env=os.environ | {"AKV_LOCAL_DIR": str(root)},
                capture_output=True,
                text=True,
                timeout=30,
            )
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")


@unittest.skipUnless(shutil.which("just"), "just is required")
class JustCompatibilityTests(unittest.TestCase):
    def test_wrappers_forward_quoted_arguments_to_mise_without_running_helpers(self):
        cases = [
            (["bootstrap", "cluster"], ["run", "//bootstrap:cluster"]),
            (
                ["talos", "apply-node", "k8s01", "--dry-run"],
                ["run", "//talos:apply-node", "k8s01", "--dry-run"],
            ),
            (
                ["talos", "download-image", "v1.14.8"],
                ["run", "//talos:download-image", "v1.14.8", ""],
            ),
            (
                ["talos", "render-config", "k8s06"],
                ["run", "//talos:render-config", "k8s06"],
            ),
            (
                ["infra", "kvm-screenshot", "output with spaces.jpg"],
                ["run", "//infrastructure:kvm-screenshot", "output with spaces.jpg"],
            ),
            (["infra", "pdu-status"], ["run", "//infrastructure:pdu-status"]),
            (
                ["infra", "pdu-off", "k8s01"],
                ["run", "//infrastructure:pdu-off", "k8s01"],
            ),
        ]
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / "mise"
            binary.write_text(
                "#!/usr/bin/env python3\nimport json,sys\nprint(json.dumps(sys.argv[1:]))\n"
            )
            binary.chmod(0o700)
            for arguments, expected in cases:
                with self.subTest(arguments=arguments):
                    result = subprocess.run(
                        ["just", "--justfile", str(ROOT / ".justfile"), *arguments],
                        cwd=ROOT,
                        env=os.environ | {"PATH": directory + os.pathsep + os.environ["PATH"]},
                        capture_output=True,
                        text=True,
                        timeout=15,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(json.loads(result.stdout), expected)


if __name__ == "__main__":
    unittest.main()
