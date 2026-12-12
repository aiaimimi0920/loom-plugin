"""Build the two optional stock downloads; no Loom checkout or network required."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from package_io import ROOT, archive, fail, load, regular_tree, sha, stage


def add_node(mcp, node):
    runtime = mcp / "runtime"
    pin = load(runtime / "node-runtime.json")
    upstream = load(runtime / "UPSTREAM.json")
    adapter = load(runtime / "PYSNOWBALL.json")
    vendor = runtime / "vendor/stock-api"
    package = load(vendor / "package.json")
    files = regular_tree(vendor)
    records = "".join(f"{sha(vendor / name)}  {name}\n" for name in files)
    if (len(files) != upstream["vendoredFileCount"] or
            hashlib.sha256(records.encode()).hexdigest() != upstream["vendoredTreeSha256"] or
            any(package[k] != upstream[k] for k in ("name", "version", "license"))):
        fail("Vendored stock-api does not match pinned upstream metadata")
    if (adapter["integrationMode"] != "api-compatible-node-adapter" or adapter["pythonRuntimeRequired"]
            or adapter["license"] != "Apache-2.0" or "Apache License" not in
            (runtime / "vendor/pysnowball/LICENSE").read_text(encoding="utf-8")):
        fail("Invalid pysnowball adapter metadata or license")
    if not node or sha(node) != pin["sha256"]:
        fail("Pinned Windows x64 Node.js executable required; provide --node")
    if subprocess.check_output([node, "--version"], text=True).strip() != "v" + pin["version"]:
        fail("Node.js version does not match pinned metadata")
    node_dir = runtime / "node"
    node_dir.mkdir()
    shutil.copyfile(node, node_dir / "node.exe")
    shutil.copyfile(node.parent / "LICENSE", node_dir / "LICENSE")
    components = []
    for item, name, purl, kind in (
        (upstream, "stock-api", f"pkg:npm/stock-api@{upstream['version']}", "library"),
        (adapter, "pysnowball", adapter["packageUrl"], "library"),
        (pin, "nodejs", f"pkg:generic/nodejs@{pin['version']}", "application"),
    ):
        components.append(dict(type=kind, name=name, version=item["version"], purl=purl,
                               licenses=[{"license": {"id": item["license"]}}]))
    components[1]["description"] = adapter["integrationMode"]
    components[2]["hashes"] = [{"alg": "SHA-256", "content": pin["sha256"]}]
    manifest = load(mcp / "mcp.server.json")
    component = dict(type="application", name=f"{manifest['publisher']['id']}/{manifest['id']}",
                     version=manifest["version"])
    sbom = dict(bomFormat="CycloneDX", specVersion="1.6", version=1,
                metadata={"component": component}, components=components)
    (runtime / "stock-api.cdx.json").write_text(json.dumps(sbom, indent=2) + "\n", encoding="utf-8", newline="\n")


def check_local_art_source(art, source):
    entry = source["entry"]
    descriptor = load(art / (entry + ".sources.json"))
    modules = descriptor["sourceFiles"]
    if (source["sdkVersion"] != "otter.art.v1" or descriptor["schemaVersion"] != 1
            or not 1 <= len(modules) <= 32 or len(set([*modules, entry])) != len(modules) + 1):
        fail("Invalid Stock Monitor Local Art source descriptor")
    data = bytearray(b'(() => {\n"use strict";\n')
    for name in [*modules, entry]:
        target = (art / name).resolve()
        if art not in target.parents or target.suffix != ".js" or target.stat().st_size > 1024 * 1024:
            fail("Invalid Stock Monitor Local Art source path")
        data.extend(target.read_bytes())
        data.extend(b"\n;\n")
        if len(data) > 1024 * 1024:
            fail("Stock Monitor Local Art source exceeds 1 MiB")
    data.extend(b"\n})();\n")
    data.decode("utf-8")
    if (len(data) > 1024 * 1024 or b"\0" in data
            or hashlib.sha256(data).hexdigest() != source["sourceDigest"]):
        fail("Stock Monitor Local Art source digest mismatch")


def check_manifests(art, mcp):
    a = load(art / "manifest.json")
    m = load(mcp / "mcp.server.json")
    if (a["id"] != "custom-stock-monitor" or a["metadata"]["packageSecurity"]["publisher"]["id"] != "neuro.official"
            or a["metadata"]["dependencies"]["framework"] != "mcp" or a["execution"]["type"] != "framework_art"
            or m["id"] != "stock-api" or m["publisher"]["id"] != "neuro.official"
            or m["transport"] != "stdio" or not m["tools"]):
        fail("Stock package identity, host or transport mismatch")
    expected = {"id": "neuro.official/stock-api", "version": "=" + m["version"]}
    if expected not in a["metadata"]["dependencies"]["mcpServers"]:
        fail("Stock Monitor requires a different stock-api version")
    if load(art / "art.runtime.json")["protocolVersion"] != "loom.art.runtime.v1":
        fail("Unexpected Art runtime protocol")
    check_local_art_source(art, a["metadata"]["otterExecution"])
    if m["entry"] != {"command": "runtime/stock-api-entry.js", "args": []}:
        fail("Stock API must use the direct JavaScript entry with bundled Node")
    entries = [m["entry"], *m["entry"].get("platforms", {}).values()]
    for entry in entries:
        target = (mcp / entry["command"]).resolve()
        if mcp not in target.parents or not target.is_file():
            fail("Invalid MCP entrypoint")
    return a["metadata"]["packageSecurity"]["publisher"]["id"], m["publisher"]["id"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("out/stock"))
    parser.add_argument("--node", type=Path, default=shutil.which("node.exe"))
    parser.add_argument("--sdk", type=Path, help="SDK loom-plugin.exe used only for signing")
    parser.add_argument("--signing-key", type=Path, help="Private publisher key outside this repository")
    args = parser.parse_args()
    output = (ROOT / args.output).resolve()
    out_root = ROOT / "out"
    if out_root not in output.parents or output.exists() or bool(args.sdk) != bool(args.signing_key):
        parser.error("Use a new child directory of out/; specify --sdk and --signing-key together.")
    if args.signing_key and ROOT in args.signing_key.resolve().parents:
        parser.error("Keep the private signing key outside this repository.")
    scratch = ROOT / ".tmp"
    if scratch.resolve() != scratch:
        fail("Refusing to stage outside repository")
    scratch.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as work:
        work = Path(work)
        art, mcp, assets = work / "art", work / "mcp", work / "assets"
        stage(ROOT / "art/stock-monitor", art, art=True)
        stage(ROOT / "mcp/stock-api", mcp)
        art_publisher, mcp_publisher = check_manifests(art, mcp)
        add_node(mcp, Path(args.node).resolve() if args.node else None)
        assets.mkdir()
        for directory, name, publisher in ((art, "custom-stock-monitor", art_publisher), (mcp, "stock-api", mcp_publisher)):
            if args.signing_key:
                subprocess.run([args.sdk.resolve(), "sign", directory, args.signing_key.resolve(), publisher],
                               check=True)
            archive(directory, assets / f"{name}.zip")
        output.parent.mkdir(parents=True, exist_ok=True)
        assets.rename(output)
    print(f"Built {'signed' if args.signing_key else 'unsigned'} stock packages: {output}")


if __name__ == "__main__":
    main()
