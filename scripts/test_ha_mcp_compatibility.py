import io
import unittest
from unittest.mock import call, patch

from check_ha_mcp_compatibility import check_compatibility, main


DIGEST = "sha256:" + "1" * 64
IMAGE = "ghcr.io/homeassistant-ai/ha-mcp:9.4.0@" + DIGEST


class HomeAssistantMcpCompatibilityTests(unittest.TestCase):
    def check(
        self, version, minimum="2026.12.0b0", image=IMAGE, digest=DIGEST,
        ha_digest=DIGEST,
    ):
        check_compatibility(
            version + "@" + DIGEST, ha_digest, image, digest, {"homeassistant": minimum}
        )

    def test_incompatible_home_assistant_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "requires Home Assistant"):
            self.check("2026.11.3")

    def test_stable_release_at_or_above_floor_is_accepted(self):
        for version in ("2026.12.0", "2026.12.1", "2027.1.0"):
            with self.subTest(version=version):
                self.check(version)

    def test_missing_or_unrecognized_metadata_fails_closed(self):
        for minimum in (None, "", "2026.12", "2026.12.0.dev1"):
            with self.subTest(minimum=minimum):
                with self.assertRaises(ValueError):
                    self.check("2026.12.0", minimum)

    def test_untrusted_or_unpinned_versions_are_rejected(self):
        for image, digest in (
            (IMAGE, "sha256:" + "2" * 64),
            ("ghcr.io/homeassistant-ai/ha-mcp:9.4.0", DIGEST),
            ("ghcr.io/example/ha-mcp:9.4.0@" + DIGEST, DIGEST),
        ):
            with self.subTest(image=image, digest=digest):
                with self.assertRaises(ValueError):
                    self.check("2026.12.0", image=image, digest=digest)

    def test_prerelease_home_assistant_fails_closed(self):
        with self.assertRaises(ValueError):
            self.check("2026.12.0b0")

    def test_home_assistant_digest_must_match_release_tag(self):
        with self.assertRaisesRegex(ValueError, "Home Assistant release tag"):
            self.check("2026.12.0", ha_digest="sha256:" + "2" * 64)

    @patch("check_ha_mcp_compatibility.urlopen")
    @patch("check_ha_mcp_compatibility.subprocess.check_output")
    @patch("check_ha_mcp_compatibility.read_manifest")
    def test_main_checks_candidate_release_and_home_assistant_pin(
        self, read_manifest, check_output, urlopen
    ):
        read_manifest.side_effect = [
            {"spec": {"values": {"controllers": {"home-assistant": {
                "containers": {"app": {"image": {
                    "repository": "ghcr.io/home-operations/home-assistant",
                    "tag": "2026.11.3@" + DIGEST,
                }}}
            }}}}},
            {"spec": {"image": IMAGE}},
        ]
        check_output.side_effect = [DIGEST + "\n", DIGEST + "\n"]
        urlopen.return_value = io.BytesIO(b'{"homeassistant":"2026.12.0b0"}')
        with self.assertRaisesRegex(ValueError, "2026.11.3"):
            main()
        self.assertEqual(check_output.call_args_list, [
            call(["crane", "digest", "ghcr.io/home-operations/home-assistant:2026.11.3"], text=True),
            call(["crane", "digest", "ghcr.io/homeassistant-ai/ha-mcp:9.4.0"], text=True),
        ])
        urlopen.assert_called_once_with(
            "https://raw.githubusercontent.com/homeassistant-ai/ha-mcp/v9.4.0/hacs.json",
            timeout=15,
        )


if __name__ == "__main__":
    unittest.main()
