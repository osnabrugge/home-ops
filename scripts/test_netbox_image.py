import copy
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from check_netbox_image import main, verify_netbox_image


CHART = {"version": "8.3.116", "appVersion": "v4.7.6"}
BASE_DIGEST = "sha256:" + "1" * 64
IMAGE = {"config": {"Labels": {
    "org.opencontainers.image.version": "4.7.6",
    "org.opencontainers.image.base.name":
        "ghcr.io/netbox-community/netbox:v4.7.6@" + BASE_DIGEST,
    "org.opencontainers.image.base.digest": BASE_DIGEST,
}}}


class NetBoxImageTests(unittest.TestCase):
    @patch("check_netbox_image.subprocess.check_output")
    @patch("check_netbox_image.read_manifest")
    def test_main_reads_inline_chart_and_honors_digest_over_tag(
        self, read_manifest, check_output
    ):
        for ref, selector in (
            ({"tag": "8.3.116"}, ":8.3.116"),
            ({"tag": "8.3.116", "digest": BASE_DIGEST}, "@" + BASE_DIGEST),
        ):
            with self.subTest(ref=ref):
                read_manifest.reset_mock()
                check_output.reset_mock()
                read_manifest.return_value = {"spec": {
                    "chart": {"kind": "OCIRepository", "spec": {
                        "url": "oci://ghcr.io/netbox-community/netbox-chart/netbox",
                        "ref": ref,
                    }},
                    "values": {"image": {
                        "registry": "ghcr.io",
                        "repository": "osnabrugge/netbox-diode",
                        "tag": "4.7.6",
                        "digest": BASE_DIGEST,
                    }},
                }}
                check_output.side_effect = [json.dumps(CHART), json.dumps(IMAGE)]
                with redirect_stdout(io.StringIO()):
                    main()
                read_manifest.assert_called_once_with(
                    Path(__file__).resolve().parents[1]
                    / "kubernetes/apps/observability/netbox/app/helmrelease.yaml"
                )
                self.assertEqual(check_output.call_args_list[0].args[0], [
                    "crane", "config",
                    "ghcr.io/netbox-community/netbox-chart/netbox" + selector,
                ])

    @patch("check_netbox_image.read_manifest")
    def test_main_rejects_non_oci_inline_chart(self, read_manifest):
        read_manifest.return_value = {"spec": {"chart": {"kind": "HelmChart"}}}
        with self.assertRaisesRegex(ValueError, "inline OCIRepository"):
            main()

    def test_matching_chart_configured_image_and_base_are_accepted(self):
        self.assertEqual(verify_netbox_image(CHART, "4.7.6", IMAGE), "4.7.6")

    def test_chart_update_cannot_silently_keep_old_application(self):
        for field in ("configured", "published", "base"):
            with self.subTest(field=field):
                image = copy.deepcopy(IMAGE)
                tag = "4.7.6"
                if field == "configured":
                    tag = "4.7.4"
                elif field == "published":
                    image["config"]["Labels"]["org.opencontainers.image.version"] = "4.7.4"
                else:
                    image["config"]["Labels"]["org.opencontainers.image.base.name"] = (
                        "ghcr.io/netbox-community/netbox:v4.7.4@" + BASE_DIGEST
                    )
                with self.assertRaisesRegex(ValueError, "matching Diode image"):
                    verify_netbox_image(CHART, tag, image)

    def test_matching_version_label_does_not_hide_invalid_base(self):
        for base, digest in (
            ("ghcr.io/netbox-community/netbox:v4.7.6", BASE_DIGEST),
            (IMAGE["config"]["Labels"]["org.opencontainers.image.base.name"], "sha256:" + "2" * 64),
        ):
            with self.subTest(base=base, digest=digest):
                image = copy.deepcopy(IMAGE)
                image["config"]["Labels"]["org.opencontainers.image.base.name"] = base
                image["config"]["Labels"]["org.opencontainers.image.base.digest"] = digest
                with self.assertRaisesRegex(ValueError, "immutable upstream base"):
                    verify_netbox_image(CHART, "4.7.6", image)


if __name__ == "__main__":
    unittest.main()
