import copy
import unittest

from check_authentik_images import verify_alignment


RELEASE = {"spec": {"chart": {
    "kind": "OCIRepository",
    "spec": {
        "url": "oci://ghcr.io/goauthentik/helm-charts/authentik",
        "ref": {"tag": "2026.11.0"},
    },
}}}


def helper(image: str) -> dict:
    return {"spec": {"jobTemplate": {"spec": {"template": {"spec": {
        "containers": [{"name": "apply", "image": image}],
    }}}}}}


class AuthentikImageTests(unittest.TestCase):
    def test_inline_chart_and_matching_helpers_accept_digest_pins(self):
        helpers = {
            "blueprints": helper("ghcr.io/goauthentik/server:2026.11.0"),
            "subjects": helper("ghcr.io/goauthentik/server:2026.11.0@sha256:" + "a" * 64),
        }
        self.assertEqual(verify_alignment(RELEASE, helpers), "2026.11.0")

    def test_missing_duplicate_or_mismatched_images_fail(self):
        for images in (
            [],
            ["ghcr.io/goauthentik/server:2026.8.2"],
            ["ghcr.io/goauthentik/server:2026.11.0"] * 2,
            ["ghcr.io/goauthentik/server:latest"],
            ["example.invalid/server:2026.11.0"],
        ):
            with self.subTest(images=images):
                manifest = helper("")
                manifest["spec"]["jobTemplate"]["spec"]["template"]["spec"]["containers"] = [
                    {"image": image} for image in images
                ]
                with self.assertRaisesRegex(ValueError, "expected one Authentik"):
                    verify_alignment(RELEASE, {"helper.yaml": manifest})

    def test_invalid_or_non_official_chart_fails(self):
        for field, value in (
            ("kind", "HelmChart"),
            ("tag", "latest"),
            ("tag", None),
            ("url", "oci://example.invalid/authentik"),
        ):
            with self.subTest(field=field, value=value):
                release = copy.deepcopy(RELEASE)
                chart = release["spec"]["chart"]
                if field == "kind":
                    chart[field] = value
                elif field == "tag":
                    chart["spec"]["ref"][field] = value
                else:
                    chart["spec"][field] = value
                with self.assertRaises(ValueError):
                    verify_alignment(release, {})


if __name__ == "__main__":
    unittest.main()
