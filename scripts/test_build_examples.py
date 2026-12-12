"""Verify optional package identities, dependency closure and published payloads without a host checkout."""

import hashlib
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from build_examples import PACKAGE_GROUPS, ROOT, build_one, stage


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
            for kind, names in PACKAGE_GROUPS:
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
                        for entry in archive.infolist():
                            self.assertEqual((entry.create_system, entry.external_attr), (0, 0x20), entry.filename)
                        manifest = json.loads(archive.read("mcp.server.json" if kind == "mcp-servers" else "manifest.json"))
                        self.assertEqual(manifest["id"], package.stem)
                        self.assertNotIn(package.stem, manifests)
                        manifests[package.stem] = manifest
                        needs_helpers = kind == "arts" and manifest["execution"]["type"] == "framework_art"
                        for member in ("runtime/common.ps1", "runtime/image-runtime-bitmap.ps1"):
                            self.assertEqual(member in archive.namelist(), needs_helpers)
            self.assertEqual(set(manifests), {
                "custom-1770146354922", "custom-image-search", "custom-1770131241684",
                "custom-remove-bg-cloud", "image-ab-compare", "neuro-image-search",
            })
            binding = manifests["custom-image-search"]["metadata"]["mcp"]
            mcp = manifests[binding["serverId"]]
            self.assertEqual(binding["packageId"], f"{mcp['publisher']['id']}/{mcp['id']}")
            self.assertIn(binding["toolName"], mcp["tools"])
            search_params = {p["id"]: p for p in manifests["custom-image-search"]["params"]}
            self.assertNotIn("result_index", search_params)
            selector = search_params["result_candidate_id"]
            self.assertEqual((selector["data_type"], selector["widget"], selector["default"]),
                             ("string", "candidate", ""))
            comparison = manifests["image-ab-compare"]
            capabilities = comparison["metadata"]["capabilities"]
            self.assertEqual(capabilities["preview"], "image-wipe")
            self.assertNotIn("imageWipeOutputs", capabilities)
            self.assertEqual(capabilities["imageWipeInputs"], ["input", "reference"])
            self.assertEqual([port["name"] for port in comparison["outputs"]], ["output"])
            self.assertEqual([port["name"] for port in comparison["inputs"]], ["input", "reference"])
            self.assertNotIn("mcpServers", comparison["metadata"]["dependencies"])


if __name__ == "__main__":
    unittest.main()
