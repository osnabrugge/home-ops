import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
PROBE = ROOT / "kubernetes/apps/auth/freeradius/app/resources/readiness.sh"


class RadiusReadinessTests(unittest.TestCase):
    def run_probe(self, response: str, status: int, credential: str = "fixture-secret"):
        with tempfile.TemporaryDirectory() as directory:
            client = Path(directory) / "radclient"
            client.write_text(
                "#!/bin/sh\n"
                "test \"$7\" = /proc/self/fd/3 || exit 3\n"
                "read -r secret < /proc/self/fd/3\n"
                "test \"$secret\" = fixture-secret || exit 3\n"
                "cat >/dev/null\n"
                "printf '%s\\n' \"$TEST_RESPONSE\"\n"
                "exit \"$TEST_STATUS\"\n"
            )
            client.chmod(0o755)
            return subprocess.run(
                ["/bin/sh", str(PROBE)], capture_output=True, text=True,
                env=os.environ | {
                    "PATH": directory + os.pathsep + os.environ["PATH"],
                    "NAS_SECRET_LOCALHOST": credential,
                    "TEST_RESPONSE": response,
                    "TEST_STATUS": str(status),
                },
                timeout=5,
            )

    def test_signed_reject_is_ready_despite_radclient_expected_accept_diagnostic(self):
        response = (
            "Received Access-Reject Id 1 from 127.0.0.1:1812\n"
            "(0) Expected Access-Accept got Access-Reject"
        )
        result = self.run_probe(response, 1)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("fixture-secret", result.stdout + result.stderr)

    def test_accept_timeout_or_invalid_authenticator_is_not_ready(self):
        for response, status in (
            ("Received Access-Accept Id 1", 0),
            ("No reply from server", 1),
            ("Received Access-Reject Id 1\nInvalid Message-Authenticator", 1),
            ("Received Access-Reject Id 1", 3),
        ):
            with self.subTest(response=response, status=status):
                result = self.run_probe(response, status)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotIn("fixture-secret", result.stdout + result.stderr)

    def test_missing_localhost_credential_fails_explicitly(self):
        result = self.run_probe("", 0, credential="")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("credential is missing", result.stderr)


if __name__ == "__main__":
    unittest.main()
