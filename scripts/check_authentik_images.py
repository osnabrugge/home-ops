import json
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
RELEASE = Path("kubernetes/apps/auth/authentik/app/helmrelease.yaml")
HELPERS = (
    Path("kubernetes/apps/auth/authentik/app/blueprint-reconcile.yaml"),
    Path("kubernetes/apps/observability/grafana-operator/identity/subject-mapping-cronjob.yaml"),
)
IMAGE = re.compile(r"ghcr\.io/goauthentik/server:(\d+\.\d+\.\d+)(?:@sha256:[a-f0-9]{64})?")


def verify_alignment(release: dict, helpers: dict[str, dict]) -> str:
    chart = release["spec"]["chart"]
    if chart.get("kind") != "OCIRepository":
        raise ValueError("Authentik must use an inline OCIRepository")
    source = chart["spec"]
    version = source["ref"].get("tag")
    if (
        source["url"] != "oci://ghcr.io/goauthentik/helm-charts/authentik"
        or not isinstance(version, str)
        or not re.fullmatch(r"\d+\.\d+\.\d+", version)
    ):
        raise ValueError("Expected an exact official Authentik chart tag")
    for path, helper in helpers.items():
        containers = helper["spec"]["jobTemplate"]["spec"]["template"]["spec"]["containers"]
        images = [IMAGE.fullmatch(container.get("image", "")) for container in containers]
        versions = [match.group(1) for match in images if match]
        if versions != [version]:
            raise ValueError(f"{path}: expected one Authentik {version} helper image; found {versions}")
    return version


def read_manifest(path: Path) -> dict:
    value = json.loads(subprocess.check_output(
        ["yq", "-o=json", ".", str(ROOT / path)], text=True
    ))
    if not isinstance(value, dict):
        raise ValueError(f"Expected one manifest object in {path}")
    return value


def main() -> None:
    version = verify_alignment(
        read_manifest(RELEASE),
        {str(path): read_manifest(path) for path in HELPERS},
    )
    print(f"Authentik chart and both helper images agree on {version}")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError) as error:
        print(f"Authentik helper image check failed: {error}", file=sys.stderr)
        raise SystemExit(1) from error
