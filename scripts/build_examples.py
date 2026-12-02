"""Build optional Art samples, Surface prototypes and the Image Search MCP without a Loom checkout."""

import argparse
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from package_io import ROOT, archive, load, stage


ARTS = ("image-compress", "image-blend", "image-blend-compress", "image-search", "color-transfer", "remove-bg")
SURFACES = ("surface-stock-card", "surface-device-dashboard", "surface-project-form")


def build_one(kind, directory, work, destination, helpers, sdk, key):
    base = "mcp" if kind == "mcp-servers" else "art"
    package = work / kind / directory
    stage(ROOT / base / directory, package)
    if kind == "mcp-servers":
        manifest = load(package / "mcp.server.json")
        publisher = manifest["publisher"]["id"]
        if manifest["transport"] != "stdio" or not manifest["tools"]:
            raise ValueError(f"Invalid MCP transport or tool list: {directory}")
        for entry in [manifest["entry"], *manifest["entry"].get("platforms", {}).values()]:
            command = (package / entry["command"]).resolve()
            if package not in command.parents or not command.is_file():
                raise ValueError(f"Invalid MCP entrypoint: {command}")
    else:
        manifest = load(package / "manifest.json")
        publisher = manifest["metadata"]["packageSecurity"]["publisher"]["id"]
        if manifest["execution"]["type"] == "framework_art":
            runtime = load(package / "art.runtime.json")
            if runtime["protocolVersion"] != "loom.art.runtime.v1":
                raise ValueError(f"Unexpected Art runtime protocol: {directory}")
            if kind == "arts":
                for src, name in (("image-runtime-common.ps1", "common.ps1"),
                                  ("image-runtime-bitmap.ps1", "image-runtime-bitmap.ps1")):
                    target = package / "runtime" / name
                    if target.exists():
                        raise ValueError(f"Conflicting package-local helper: {name}")
                    shutil.copyfile(helpers / src, target)
        elif manifest["execution"]["type"] != "workflow" or not (package / "workflow.yaml").is_file():
            raise ValueError(f"Unknown or incomplete Art execution type: {directory}")

    package_id = manifest["id"]
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", package_id):
        raise ValueError(f"Invalid package id: {package_id}")
    if key:
        subprocess.run([sdk, "sign", package, key, publisher], check=True)
    # SDK 0.2.2 validates framework Art directories, not declarative workflows or MCP directories.
    if sdk and kind != "mcp-servers" and manifest["execution"]["type"] == "framework_art":
        subprocess.run([sdk, "validate", package], check=True)
    archive(package, destination / (package_id + ".zip"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("out/optional-examples"))
    parser.add_argument("--sdk", type=Path, help="Optional loom-plugin.exe for package validation and signing")
    parser.add_argument("--signing-key", type=Path, help="Private publisher key outside this repository")
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    if ROOT / "out" not in output.parents or output.exists():
        parser.error("Use a new child directory of out/.")
    key = args.signing_key.resolve() if args.signing_key else None
    sdk = args.sdk.resolve() if args.sdk else None
    if key and (not sdk or ROOT in key.parents):
        parser.error("Signing requires --sdk and a key outside this repository.")
    scratch = ROOT / ".tmp"
    if scratch.resolve() != scratch:
        raise ValueError("Refusing to stage outside repository")
    scratch.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as tmp:
        work = Path(tmp)
        assets = work / "packages"
        stage(ROOT / "shared", work / "helpers")
        for kind, names in (("arts", ARTS), ("surfaces", SURFACES), ("mcp-servers", ("image-search",))):
            folder = assets / kind
            folder.mkdir(parents=True)
            for name in names:
                build_one(kind, name, work, folder, work / "helpers", sdk, key)
        output.parent.mkdir(parents=True, exist_ok=True)
        assets.rename(output)
    print(f"Built 6 Art samples, 3 Surface prototypes and 1 MCP package: {output}")


if __name__ == "__main__":
    main()
