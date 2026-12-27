import copy
from contextlib import redirect_stderr, redirect_stdout
import io
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from check_netbox_image import main, verify_netbox_image, verify_operator_dependency


CHART = {"version": "8.3.116", "appVersion": "v4.7.6"}
OPERATOR = {"version": "1.2.228", "dependencies": [
    {"name": "netbox", "version": "^8.3.116"},
]}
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
                read_manifest.side_effect = [{"spec": {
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
                }}, {"spec": {"chart": {"kind": "OCIRepository", "spec": {
                    "url": "oci://ghcr.io/netbox-community/netbox-chart/netbox-operator",
                    "ref": {"tag": "1.2.228"},
                }}}}]
                check_output.side_effect = [
                    json.dumps(CHART), json.dumps(OPERATOR), json.dumps(IMAGE),
                ]
                with redirect_stdout(io.StringIO()):
                    main()
                self.assertEqual(
                    [call.args[0] for call in read_manifest.call_args_list],
                    [
                        Path(__file__).resolve().parents[1]
                        / f"kubernetes/apps/observability/{app}/app/helmrelease.yaml"
                        for app in ("netbox", "netbox-operator")
                    ],
                )
                self.assertEqual(check_output.call_args_list[0].args[0], [
                    "crane", "config",
                    "ghcr.io/netbox-community/netbox-chart/netbox" + selector,
                ])

    def test_operator_range_accepts_compatible_standalone_patch_not_exact_lockstep(self):
        for constraint, version in (
            ("^8.4.6", "8.4.7"), ("8.4.7", "8.4.7"),
            ("^0.4.6", "0.4.7"), ("^0.0.6", "0.0.6"),
        ):
            with self.subTest(constraint=constraint, version=version):
                verify_operator_dependency(
                    {"version": "1.2.230", "dependencies": [
                        {"name": "netbox", "version": constraint},
                    ]},
                    {"version": version},
                )

    def test_operator_dependency_drift_fails_before_image_validation(self):
        for constraint, version in (
            ("^8.4.6", "8.4.4"), ("^8.4.6", "9.0.0"),
            ("8.4.6", "8.4.7"), ("^0.4.6", "0.5.0"), ("^0.0.6", "0.0.7"),
        ):
            with self.subTest(constraint=constraint, version=version):
                with self.assertRaisesRegex(ValueError, "Coordinate the chart"):
                    verify_operator_dependency(
                        {"version": "1.2.230", "dependencies": [
                            {"name": "netbox", "version": constraint},
                        ]},
                        {"version": version},
                    )

    def test_unknown_or_missing_operator_constraint_fails_explicitly(self):
        for dependencies in (
            [], [{"name": "netbox", "version": ">=8.4.6"}],
        ):
            with self.subTest(dependencies=dependencies):
                with self.assertRaises(ValueError):
                    verify_operator_dependency(
                        {"version": "1.2.230", "dependencies": dependencies}, CHART,
                    )

    @patch("check_netbox_image.read_manifest")
    def test_main_rejects_non_oci_inline_chart(self, read_manifest):
        read_manifest.return_value = {"spec": {"chart": {"kind": "HelmChart"}}}
        with self.assertRaisesRegex(ValueError, "inline OCIRepository"):
            main()

    def test_matching_chart_configured_image_and_base_are_accepted(self):
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            self.assertEqual(verify_netbox_image(CHART, "4.7.6", IMAGE), "4.7.6")
        self.assertEqual(stderr.getvalue(), "")

    def test_equivalent_oci_chart_accepts_only_the_verified_patch(self):
        def image(published, base):
            return {"config": {"Labels": {
                "org.opencontainers.image.version": published,
                "org.opencontainers.image.base.name":
                    f"ghcr.io/netbox-community/netbox:v{base}@{BASE_DIGEST}",
                "org.opencontainers.image.base.digest": BASE_DIGEST,
            }}}

        chart = {"version": "8.5.0", "appVersion": "v4.7.7"}
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            self.assertEqual(
                verify_netbox_image(chart, "4.7.8", image("4.7.8", "4.7.8")),
                "4.7.8",
            )
        self.assertEqual(
            stderr.getvalue(),
            "Waiver: chart 8.5.0 declares NetBox 4.7.7; "
            "accepting the published 4.7.8 image until the chart moves.\n",
        )
        for version, tag, published, base in (
            ("8.4.7", "4.7.8", "4.7.8", "4.7.8"),
            ("8.5.0", "4.7.9", "4.7.9", "4.7.9"),
            ("8.5.0", "4.7.8", "4.7.7", "4.7.8"),
            ("8.5.0", "4.7.8", "4.7.8", "4.7.7"),
        ):
            with self.subTest(version=version, tag=tag, published=published, base=base):
                with redirect_stderr(io.StringIO()), self.assertRaisesRegex(
                    ValueError, "matching Diode image",
                ):
                    verify_netbox_image(
                        dict(chart, version=version), tag, image(published, base)
                    )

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
