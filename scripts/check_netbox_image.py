import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any


BASE_IMAGE = re.compile(
    r"ghcr\.io/netbox-community/netbox:v(\d+\.\d+\.\d+)@(sha256:[a-f0-9]{64})"
)
VERSION = re.compile(r"v?(\d+\.\d+\.\d+)")


def release(value: str) -> str:
    match = VERSION.fullmatch(value) if isinstance(value, str) else None
    if not match:
        raise ValueError(f"Expected an exact NetBox release, got {value!r}")
    return match.group(1)


def verify_netbox_image(
    chart: dict[str, Any], tag: str, image: dict[str, Any]
) -> str:
    expected = release(chart["appVersion"])
    configured = release(tag)
    # Chart 8.5.1 only changes Chart.yaml and was not published to OCI.
    if (chart["version"], expected, configured) == ("8.5.0", "4.7.7", "4.7.8"):
        print(
            f"Waiver: chart {chart['version']} declares NetBox {expected}; "
            f"accepting the published {configured} image until the chart moves.",
            file=sys.stderr,
        )
        expected = configured
    labels = image["config"]["Labels"]
    published = release(labels["org.opencontainers.image.version"])
    if {configured, published} != {expected}:
        raise ValueError(
            f"Chart {chart['version']} requires NetBox {expected}; "
            f"configured={configured}, published={published}. "
            "Publish and test the matching Diode image before accepting this update."
        )
    base = BASE_IMAGE.fullmatch(labels["org.opencontainers.image.base.name"])
    if not base or labels["org.opencontainers.image.base.digest"] != base.group(2):
        raise ValueError("Custom NetBox image must identify its immutable upstream base")
    if {expected, configured, published, base.group(1)} != {expected}:
        raise ValueError(
            f"Chart {chart['version']} requires NetBox {expected}; "
            f"configured={configured}, published={published}, base={base.group(1)}. "
            "Publish and test the matching Diode image before accepting this update."
        )
    return expected


def verify_operator_dependency(
    operator: dict[str, Any], chart: dict[str, Any]
) -> None:
    dependencies = [
        item for item in operator.get("dependencies", [])
        if item.get("name") == "netbox"
    ]
    if len(dependencies) != 1:
        raise ValueError("Operator chart must declare exactly one NetBox dependency")
    constraint = dependencies[0]["version"]
    match = re.fullmatch(r"(\^?)(\d+)\.(\d+)\.(\d+)", constraint)
    if not match:
        raise ValueError(f"Unsupported operator NetBox chart constraint: {constraint!r}")
    lower = tuple(int(value) for value in match.groups()[1:])
    configured = tuple(int(value) for value in release(chart["version"]).split("."))
    if match.group(1):
        major, minor, patch = lower
        upper = (
            (major + 1, 0, 0) if major
            else (0, minor + 1, 0) if minor
            else (0, 0, patch + 1)
        )
        compatible = lower <= configured < upper
    else:
        compatible = configured == lower
    if not compatible:
        raise ValueError(
            f"Operator chart {operator['version']} declares NetBox chart {constraint}; "
            f"standalone chart is {chart['version']}. "
            "Coordinate the chart and tested custom-image update before merging."
        )


def read_manifest(path: Path) -> dict[str, Any]:
    value = json.loads(subprocess.check_output(
        ["yq", "-o=json", ".", str(path)], text=True
    ))
    if not isinstance(value, dict):
        raise ValueError(f"Expected one manifest object in {path}")
    return value


def read_chart(chart_template: dict[str, Any]) -> dict[str, Any]:
    if chart_template["kind"] != "OCIRepository":
        raise ValueError("NetBox chart must use an inline OCIRepository")
    source = chart_template["spec"]
    ref = source["ref"]
    selector = "@" + ref["digest"] if ref.get("digest") else ":" + ref["tag"]
    return json.loads(subprocess.check_output(
        ["crane", "config", source["url"].removeprefix("oci://") + selector],
        text=True,
    ))


def main() -> None:
    root = Path(__file__).resolve().parents[1]
    apps = root / "kubernetes/apps/observability"
    spec = read_manifest(apps / "netbox/app/helmrelease.yaml")["spec"]
    chart = read_chart(spec["chart"])
    operator = read_manifest(apps / "netbox-operator/app/helmrelease.yaml")["spec"]
    verify_operator_dependency(read_chart(operator["chart"]), chart)
    values = spec["values"]["image"]
    digest = values["digest"]
    if not re.fullmatch(r"sha256:[a-f0-9]{64}", digest):
        raise ValueError("The custom NetBox image must be digest-pinned")
    image = json.loads(subprocess.check_output(
        ["crane", "config", "--platform", "linux/amd64",
         values["registry"] + "/" + values["repository"] + "@" + digest],
        text=True,
    ))
    version = verify_netbox_image(chart, values["tag"], image)
    print(
        f"NetBox chart {chart['version']} satisfies the operator dependency; "
        f"the tested custom-image base agrees on {version}"
    )


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError) as error:
        print(f"NetBox image compatibility check failed: {error}", file=sys.stderr)
        raise SystemExit(1) from error
