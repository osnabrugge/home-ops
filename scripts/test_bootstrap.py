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
            (["kube", "apply-ks", "test-ns", "test-app"], ["run", "//kubernetes:apply-ks", "test-ns", "test-app"]),
            (["kube", "browse-pvc", "test-ns", "claim with spaces"], ["run", "//kubernetes:browse-pvc", "test-ns", "claim with spaces"]),
            (["kube", "debug-node", "k8s06"], ["run", "//kubernetes:debug-node", "k8s06"]),
            (["kube", "delete-ks", "test-ns", "test-app"], ["run", "//kubernetes:delete-ks", "test-ns", "test-app"]),
            (["kube", "prune-pods"], ["run", "//kubernetes:prune-pods"]),
            (["kube", "rbd-ro"], ["run", "//kubernetes:rbd-ro", "0"]),
            (["kube", "rbd-ro", "1"], ["run", "//kubernetes:rbd-ro", "1"]),
            (["kube", "health-sweep"], ["run", "//kubernetes:health-sweep"]),
            (["kube", "maintenance-start"], ["run", "//kubernetes:maintenance-start", "2"]),
            (["kube", "maintenance-stop"], ["run", "//kubernetes:maintenance-stop"]),
            (["kube", "maintenance-status"], ["run", "//kubernetes:maintenance-status"]),
            (["kube", "sync", "ks"], ["run", "//kubernetes:sync", "ks"]),
            (["kube", "view-secret", "test-ns", "test-secret"], ["run", "//kubernetes:view-secret", "--metadata-only", "test-ns", "test-secret"]),
            (["kube", "seed-sops-key", "test-ns"], ["run", "//kubernetes:seed-sops-key", "test-ns"]),
            (["kube", "seed-kopiur-secret", "test-ns"], ["run", "//kubernetes:seed-kopiur-secret", "test-ns"]),
            (["kube", "render-local-ks", "test-ns", "test-app"], ["run", "//kubernetes:render-local-ks", "test-ns", "test-app"]),
            (["log", "info", "message with spaces", "key", "value with spaces"], ["run", "//:log", "info", "message with spaces", "key", "value with spaces"]),
            (["template", "template with spaces", "-D", "name=value with spaces"], ["run", "//:template", "template with spaces", "-D", "name=value with spaces"]),
        ]
        with tempfile.TemporaryDirectory() as directory:
            project = Path(directory) / "project"
            project.mkdir()
            shutil.copyfile(ROOT / ".justfile", project / ".justfile")
            for module in ("akv", "bootstrap", "infrastructure", "kubernetes", "talos"):
                (project / module).mkdir()
                shutil.copyfile(ROOT / module / "mod.just", project / module / "mod.just")
            binary = Path(directory) / "mise"
            binary.write_text(
                "#!/usr/bin/env python3\nimport json,sys\nprint(json.dumps(sys.argv[1:]))\n"
            )
            binary.chmod(0o700)
            for command in ("kubectl", "talosctl", "curl", "az", "ssh", "gum", "minijinja-cli"):
                blocker = Path(directory) / command
                blocker.write_text("#!/bin/sh\necho 'unexpected operational command' >&2\nexit 91\n")
                blocker.chmod(0o700)
            for arguments, expected in cases:
                with self.subTest(arguments=arguments):
                    result = subprocess.run(
                        ["just", "--justfile", str(project / ".justfile"), *arguments],
                        cwd=project,
                        env=os.environ | {"PATH": directory + os.pathsep + os.environ["PATH"]},
                        capture_output=True,
                        text=True,
                        timeout=15,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(json.loads(result.stdout), expected)


class KubernetesTaskTests(unittest.TestCase):
    def test_secret_view_modes_preserve_legacy_metadata_and_native_decode(self):
        task = tomllib.loads((ROOT / "kubernetes/mise.toml").read_text())["tasks"]["view-secret"]
        with tempfile.TemporaryDirectory() as directory:
            stub = Path(directory) / "kubectl"
            stub.write_text("#!/usr/bin/env python3\nimport json,sys\nprint(json.dumps(sys.argv[1:]))\n")
            stub.chmod(0o700)
            for metadata, expected in (
                ("true", ["get", "secret", "-n", "test-ns", "test-secret"]),
                ("false", ["view-secret", "-n", "test-ns", "test-secret"]),
            ):
                with self.subTest(metadata=metadata):
                    result = subprocess.run(
                        ["bash", "-euo", "pipefail", "-c", task["run"]],
                        env=os.environ | {
                            "PATH": directory + os.pathsep + os.environ["PATH"],
                            "KUBECONFIG": "/dev/null",
                            "usage_ns": "test-ns",
                            "usage_secret": "test-secret",
                            "usage_metadata_only": metadata,
                        },
                        capture_output=True, text=True, timeout=15,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(json.loads(result.stdout), expected)

    def test_seed_tasks_preserve_payload_and_existing_ssa_managers(self):
        tasks = tomllib.loads((ROOT / "kubernetes/mise.toml").read_text())["tasks"]
        secret = {
            "apiVersion": "v1", "kind": "Secret",
            "metadata": {
                "name": "synthetic-test-secret", "namespace": "source",
                "uid": "synthetic-uid", "resourceVersion": "1",
                "creationTimestamp": "2026-01-01T00:00:00Z",
                "managedFields": [], "ownerReferences": [{"name": "synthetic-owner"}],
                "labels": {"test": "label"}, "annotations": {"test": "annotation"},
            },
            "data": {"test": "c3ludGhldGlj"},
        }
        with tempfile.TemporaryDirectory() as directory:
            stub = Path(directory) / "kubectl"
            stub.write_text(
                "#!/usr/bin/env python3\nimport json,os,sys\n"
                "if sys.argv[1]=='get': print(os.environ['TEST_SECRET'])\n"
                "elif sys.argv[1]=='apply': print(json.dumps({"
                "'args':sys.argv[1:],'manifest':json.load(sys.stdin)}))\n"
                "else: sys.exit(91)\n"
            )
            stub.chmod(0o700)
            for name, manager in (
                ("seed-sops-key", "just-seed-sops-key"),
                ("seed-kopiur-secret", "just-seed-kopiur"),
            ):
                with self.subTest(task=name):
                    result = subprocess.run(
                        ["bash", "-euo", "pipefail", "-c", tasks[name]["run"]],
                        env=os.environ | {
                            "PATH": directory + os.pathsep + os.environ["PATH"],
                            "KUBECONFIG": "/dev/null",
                            "usage_ns": "test-destination",
                            "TEST_SECRET": json.dumps(secret),
                        },
                        capture_output=True, text=True, timeout=15,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    actual = json.loads(result.stdout)
                    self.assertEqual(actual["args"], [
                        "apply", "--server-side", f"--field-manager={manager}",
                        "-n", "test-destination", "-f", "-",
                    ])
                    metadata = {"name": "synthetic-test-secret"}
                    if name == "seed-sops-key":
                        metadata |= {
                            key: secret["metadata"][key] for key in ("labels", "annotations")
                        }
                    self.assertEqual(actual["manifest"], secret | {"metadata": metadata})

    def test_support_tasks_use_the_monorepo_root_and_forward_arguments(self):
        tasks = tomllib.loads((ROOT / "kubernetes/mise.toml").read_text())["tasks"]
        with tempfile.TemporaryDirectory(prefix="task root with spaces ") as directory:
            root = Path(directory)
            scripts = root / "scripts"
            scripts.mkdir()
            for name in ("health-sweep.sh", "maintenance-silence.sh", "rbd-readonly.sh"):
                stub = scripts / name
                stub.write_text(
                    "#!/usr/bin/env python3\nimport json,sys\nfrom pathlib import Path\n"
                    "print(json.dumps([Path(sys.argv[0]).name,*sys.argv[1:]]))\n"
                )
                stub.chmod(0o700)
            for name, arguments, expected in (
                ("health-sweep", {}, ["health-sweep.sh"]),
                ("maintenance-start", {"usage_hours": "3"}, ["maintenance-silence.sh", "start", "3"]),
                ("maintenance-stop", {}, ["maintenance-silence.sh", "stop"]),
                ("maintenance-status", {}, ["maintenance-silence.sh", "status"]),
                ("rbd-ro", {"usage_fix": "0"}, ["rbd-readonly.sh", "0"]),
            ):
                with self.subTest(task=name):
                    result = subprocess.run(
                        ["bash", "-euo", "pipefail", "-c", tasks[name]["run"]],
                        env=os.environ | {
                            "MISE_MONOREPO_ROOT": str(root), "KUBECONFIG": "/dev/null",
                        } | arguments,
                        capture_output=True, text=True, timeout=15,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(json.loads(result.stdout.splitlines()[-1]), expected)


@unittest.skipUnless(shutil.which("jq"), "jq is required")
class RbdReadonlyTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.calls = self.root / "calls"
        helper = r'''#!/usr/bin/env python3
import json, os, sys
from pathlib import Path
name, args = Path(sys.argv[0]).name, sys.argv[1:]
with open(os.environ["TEST_CALLS"], "a") as f:
    f.write(json.dumps([name, *args]) + "\n")
if name == "talosctl":
    if args[1] == os.environ.get("TEST_NODE_FAILURE"):
        print("synthetic node read failure", file=sys.stderr)
        sys.exit(1)
    if args[1].endswith(".51") and os.environ.get("TEST_MOUNT", "1") == "1":
        print("/dev/rbd8 /var/lib/kubelet/plugins/kubernetes.io/csi/pv/pvc-01234567-abcd/globalmount ext4 rw,emergency_ro 0 0")
elif args[:2] == ["get", "pv"]:
    if os.environ.get("TEST_PV_FAILURE"):
        sys.exit(1)
    print(os.environ.get("TEST_CLAIM", "printing/test-claim"))
elif args[:2] == ["get", "pods"]:
    print(json.dumps({"items": [{
        "metadata": {"name": "test-app"},
        "spec": {"volumes": [{"persistentVolumeClaim": {"claimName": "test-claim"}}]}
    }]}))
elif args[-2:] == ["ceph", "health"]:
    health_calls = sum(
        json.loads(line)[-2:] == ["ceph", "health"]
        for line in Path(os.environ["TEST_CALLS"]).read_text().splitlines()
    )
    print(os.environ.get(
        "TEST_FINAL_CEPH_HEALTH" if health_calls > 1 else "TEST_CEPH_HEALTH",
        "HEALTH_OK",
    ))
elif args[:2] != ["delete", "pod"]:
    sys.exit(99)
'''
        for name in ("kubectl", "talosctl"):
            path = self.root / name
            path.write_text(helper)
            path.chmod(0o700)
        self.env = os.environ | {
            "PATH": directory.name + os.pathsep + os.environ["PATH"],
            "KUBECONFIG": "/dev/null",
            "TALOSCONFIG": "/dev/null",
            "TEST_CALLS": str(self.calls),
        }

    def run_scan(self, fix="0", **env):
        return subprocess.run(
            ["bash", str(ROOT / "scripts/rbd-readonly.sh"), fix],
            env=self.env | env, capture_output=True, text=True, timeout=15,
        )

    def recorded(self):
        if not self.calls.exists():
            return []
        return [json.loads(line) for line in self.calls.read_text().splitlines()]

    def test_default_scan_reports_mounts_without_mutations_or_health_exec(self):
        result = self.run_scan()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("printing/test-claim  pod=test-app", result.stdout)
        self.assertFalse(any(c[1:3] == ["delete", "pod"] or c[-2:] == ["ceph", "health"] for c in self.recorded()))

    def test_unreachable_node_or_claim_lookup_never_reports_a_clean_scan(self):
        for env, message in (
            ({"TEST_NODE_FAILURE": "192.168.42.52"}, "scan incomplete"),
            ({"TEST_PV_FAILURE": "1"}, "scan incomplete"),
            ({"TEST_CLAIM": "/"}, "no complete claim reference"),
        ):
            with self.subTest(env=env):
                result = self.run_scan("1", **env)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
                self.assertNotIn("No emergency_ro volumes found", result.stdout)
                self.assertFalse(any(c[1:3] == ["delete", "pod"] for c in self.recorded()))
                self.calls.unlink()

    def test_unhealthy_ceph_refuses_fix_without_pod_deletion(self):
        for env in (
            {"TEST_CEPH_HEALTH": "HEALTH_WARN"},
            {"TEST_FINAL_CEPH_HEALTH": "HEALTH_WARN"},
        ):
            with self.subTest(env=env):
                result = self.run_scan("1", **env)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("REFUSING", result.stderr)
                self.assertFalse(any(c[1:3] == ["delete", "pod"] for c in self.recorded()))
                self.calls.unlink()

    def test_no_matching_mounts_is_a_successful_complete_read_only_scan(self):
        result = self.run_scan(TEST_MOUNT="0")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("No emergency_ro volumes found.", result.stdout)
        self.assertEqual(len(self.recorded()), 6)
        self.assertTrue(all(c[0] == "talosctl" for c in self.recorded()))

    def test_fix_waits_for_complete_scan_and_final_health_check(self):
        result = self.run_scan("1")
        self.assertEqual(result.returncode, 0, result.stderr)
        calls = self.recorded()
        deletes = [i for i, c in enumerate(calls) if c[1:3] == ["delete", "pod"]]
        self.assertEqual(len(deletes), 1)
        self.assertEqual(calls[deletes[0]], ["kubectl", "delete", "pod", "-n", "printing", "test-app", "--wait=false"])
        self.assertEqual(sum(c[0] == "talosctl" for c in calls), 6)
        self.assertEqual(calls[deletes[0] - 1][-2:], ["ceph", "health"])
        self.assertTrue(all(i < deletes[0] for i, c in enumerate(calls) if c[0] == "talosctl"))

    def test_invalid_mode_does_not_contact_any_host(self):
        result = self.run_scan("invalid")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Usage:", result.stderr)
        self.assertFalse(self.recorded())


if __name__ == "__main__":
    unittest.main()
