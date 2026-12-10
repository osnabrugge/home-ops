import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
IMAGE = re.compile(
    r"(ghcr\.io/homeassistant-ai/ha-mcp):(\d+\.\d+\.\d+)@(sha256:[a-f0-9]{64})"
)
HA_REPOSITORY = "ghcr.io/home-operations/home-assistant"
HA_TAG = re.compile(r"(\d+\.\d+\.\d+)@(sha256:[a-f0-9]{64})")
FLOOR = re.compile(r"(\d+)\.(\d+)\.(\d+)(?:(a|b|rc)(\d+))?")


def version(value: str, *, stable: bool = False) -> tuple[int, int, int]:
    match = FLOOR.fullmatch(value) if isinstance(value, str) else None
    if not match or (stable and match.group(4)):
        raise ValueError(f"Unrecognized Home Assistant version: {value!r}")
    return tuple(int(part) for part in match.group(1, 2, 3))


def check_compatibility(
    ha_tag: str, ha_digest: str, image: str, digest: str, metadata: dict
) -> None:
    ha = HA_TAG.fullmatch(ha_tag) if isinstance(ha_tag, str) else None
    mcp = IMAGE.fullmatch(image) if isinstance(image, str) else None
    if not ha or not mcp:
        raise ValueError("Expected digest-pinned Home Assistant and ha-mcp release images")
    if ha_digest != ha.group(2):
        raise ValueError("The Home Assistant release tag does not match the configured digest")
    if digest != mcp.group(3):
        raise ValueError("The ha-mcp release tag does not match the configured digest")
    minimum = metadata.get("homeassistant")
    if version(ha.group(1), stable=True) < version(minimum):
        raise ValueError(
            f"ha-mcp {mcp.group(2)} requires Home Assistant {minimum} or newer; "
            f"configured Home Assistant is {ha.group(1)}"
        )


def read_manifest(path: str) -> dict:
    value = json.loads(subprocess.check_output(
        ["yq", "-o=json", ".", str(ROOT / path)], text=True
    ))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a single manifest in {path}")
    return value


def main() -> None:
    ha = read_manifest("kubernetes/apps/default/home-assistant/app/helmrelease.yaml")
    mcp = read_manifest("kubernetes/apps/default/home-assistant/mcp/app/mcpserver.yaml")
    image = mcp["spec"]["image"]
    ha_image = ha["spec"]["values"]["controllers"]["home-assistant"]["containers"]["app"]["image"]
    tag = ha_image["tag"]
    ha_match = HA_TAG.fullmatch(tag) if isinstance(tag, str) else None
    if ha_image["repository"] != HA_REPOSITORY or not ha_match:
        raise ValueError("Expected a digest-pinned Home Assistant release image")
    match = IMAGE.fullmatch(image) if isinstance(image, str) else None
    if not match:
        raise ValueError("Expected a digest-pinned ha-mcp release image")
    ha_digest = subprocess.check_output(
        ["crane", "digest", f"{HA_REPOSITORY}:{ha_match.group(1)}"], text=True
    ).strip()
    digest = subprocess.check_output(
        ["crane", "digest", f"{match.group(1)}:{match.group(2)}"], text=True
    ).strip()
    url = f"https://raw.githubusercontent.com/homeassistant-ai/ha-mcp/v{match.group(2)}/hacs.json"
    with urlopen(url, timeout=15) as response:
        metadata = json.load(response)
    if not isinstance(metadata, dict):
        raise ValueError("Expected ha-mcp release compatibility metadata")
    check_compatibility(tag, ha_digest, image, digest, metadata)
    print(f"ha-mcp {match.group(2)} requires Home Assistant {metadata['homeassistant']}; configured {tag}")


if __name__ == "__main__":
    try:
        main()
    except (KeyError, ValueError, OSError, subprocess.SubprocessError) as error:
        print(f"Home Assistant MCP compatibility check failed: {error}", file=sys.stderr)
        raise SystemExit(1) from error
