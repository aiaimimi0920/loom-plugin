"""Verify optional package identities, dependency closure and published payloads without a host checkout."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from build_examples import ARTS, SURFACES, ROOT, build_one, stage


class ExamplePackages(unittest.TestCase):
    def test_art_and_mcp_payloads(self):
        scratch = ROOT / ".tmp"
        self.assertEqual(scratch.resolve(), scratch)
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as tmp:
            work = Path(tmp)
            output = work / "packages"
            output.mkdir()
            stage(ROOT / "shared", work / "helpers")
            manifests = {}
            for kind, names in (("arts", ARTS), ("surfaces", SURFACES), ("mcp-servers", ("image-search",))):
                group = output / kind
                group.mkdir()
                for name in names:
                    build_one(kind, name, work, group, work / "helpers", None, None)
                self.assertEqual(len(list(group.glob("*.zip"))), len(names))
                for package in group.glob("*.zip"):
                    sha = hashlib.sha256(package.read_bytes()).hexdigest()
                    self.assertEqual(package.with_suffix(".zip.sha256").read_text(), f"{sha}  {package.name}\n")
                    with zipfile.ZipFile(package) as archive:
                        self.assertIsNone(archive.testzip())
                        manifest = json.loads(archive.read("mcp.server.json" if kind == "mcp-servers" else "manifest.json"))
                        self.assertEqual(manifest["id"], package.stem)
                        self.assertNotIn(package.stem, manifests)
                        manifests[package.stem] = manifest
                        needs_helpers = kind == "arts" and manifest["execution"]["type"] == "framework_art"
                        for member in ("runtime/common.ps1", "runtime/image-runtime-bitmap.ps1"):
                            self.assertEqual(member in archive.namelist(), needs_helpers)
            workflow = manifests["custom-image-blend-compress-workflow"]
            for art in workflow["metadata"]["dependencies"]["arts"]:
                self.assertEqual(manifests[art.split("/")[1]]["metadata"]["art"]["qualifiedId"], art)
            binding = manifests["custom-image-search"]["metadata"]["mcp"]
            mcp = manifests[binding["serverId"]]
            self.assertEqual(binding["packageId"], f"{mcp['publisher']['id']}/{mcp['id']}")
            self.assertIn(binding["toolName"], mcp["tools"])


if __name__ == "__main__":
    unittest.main()
