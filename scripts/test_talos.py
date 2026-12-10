import base64
import json
import shutil
import subprocess
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


@unittest.skipUnless(
    all(shutil.which(tool) for tool in ("minijinja-cli", "talosctl", "yq")),
    "Talos configuration tools are required",
)
class TalosConfigurationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.secrets = cls.command(["talosctl", "gen", "secrets", "-o", "-"])
        cls.bundle = json.loads(cls.command(["yq", "-o=json"], cls.secrets))
        cls.secrets += "\nnut:\n  password: validation-only\n"

    @staticmethod
    def command(args, data=None):
        result = subprocess.run(
            args, input=data, text=True, capture_output=True, timeout=30
        )
        if result.returncode:
            raise AssertionError(f"{args[0]} failed: {result.stderr}")
        return result.stdout

    def render(self, path, *defines):
        return self.command(
            ["minijinja-cli", str(path), "-", *defines], self.secrets
        )

    def test_all_nodes_validate_with_original_role_specific_credentials(self):
        ca = base64.b64decode(self.bundle["certs"]["k8s"]["crt"]).decode()
        for patch in sorted((ROOT / "talos/nodes").glob("*/*.yaml.j2")):
            node = patch.name.removesuffix(".yaml.j2")
            role = patch.parent.name
            with self.subTest(node=node):
                shared = self.render(
                    ROOT / "talos/cluster.yaml.j2",
                    "-D", f"node={node}", "-D", "schematic=validate",
                )
                role_patch = self.render(ROOT / f"talos/{role}.yaml.j2")
                node_patch = self.render(patch)
                config = self.command(
                    ["talosctl", "machineconfig", "patch", "/dev/stdin",
                     "-p", role_patch, "-p", node_patch],
                    shared,
                )
                self.command(
                    ["talosctl", "validate", "--strict", "--mode", "metal", "-c", "/dev/stdin"],
                    config,
                )
                docs = [
                    item
                    for line in self.command(["yq", "-o=json", "-I=0", "[.]"], config).splitlines()
                    for item in json.loads(line)
                ]
                legacy = next(doc for doc in docs if "machine" in doc)
                trust = next(doc for doc in docs if doc.get("kind") == "KubeAPIServerCAConfig")
                cluster = next(doc for doc in docs if doc.get("kind") == "KubeClusterConfig")
                hostname = next(doc for doc in docs if doc.get("kind") == "HostnameConfig")
                self.assertEqual(cluster["endpoint"], "https://k8s.in.homeops.ca:6443")
                self.assertEqual(hostname["hostname"], node)
                self.assertIn(ca, trust["acceptedCAs"])
                self.assertEqual(legacy["cluster"]["token"], self.bundle["secrets"]["bootstraptoken"])
                self.assertEqual(legacy["machine"]["token"], self.bundle["trustdinfo"]["token"])
                if role == "controlplane":
                    self.assertEqual(legacy["machine"]["type"], "controlplane")
                    self.assertEqual(legacy["machine"]["ca"]["key"], self.bundle["certs"]["os"]["key"])
                    self.assertEqual(legacy["cluster"]["etcd"]["ca"], self.bundle["certs"]["etcd"])
                    self.assertEqual(
                        trust["issuingCA"]["key"],
                        base64.b64decode(self.bundle["certs"]["k8s"]["key"]).decode(),
                    )
                else:
                    self.assertEqual(legacy["machine"]["type"], "worker")
                    self.assertFalse(legacy["machine"]["ca"].get("key"))
                    self.assertFalse(trust.get("issuingCA"))
                    self.assertFalse(legacy["cluster"].get("etcd", {}).get("ca", {}).get("key"))


if __name__ == "__main__":
    unittest.main()
