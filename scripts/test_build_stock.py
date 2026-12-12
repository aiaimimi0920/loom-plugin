"""Negative packaging contract tests; never write into the real plugin sources."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import build_stock as builder


class PackageTests(unittest.TestCase):
    def setUp(self):
        scratch = builder.ROOT / ".tmp"
        self.assertEqual(scratch.resolve(), scratch)
        scratch.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.tmp.cleanup)
        self.work = Path(self.tmp.name)

    def test_local_files_are_rejected(self):
        for name in (".env", "node_modules", "private.key", "publisher-key-dev.json"):
            directory = self.work / ("case-" + name)
            directory.mkdir()
            (directory / name).touch()
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "Local-only"):
                builder.stage(directory, self.work / "dest")

    def test_wrong_version_rejected(self):
        art = builder.ROOT / "art/stock-monitor"
        mcp = self.work / "mcp"
        mcp.mkdir()
        manifest = builder.load(builder.ROOT / "mcp/stock-api/mcp.server.json")
        manifest["version"] = "0.0.0"
        (mcp / "mcp.server.json").write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "different stock-api version"):
            builder.check_manifests(art, mcp)

    def test_windows_powershell_wrapper_is_not_a_release_entry(self):
        art = builder.ROOT / "art/stock-monitor"
        mcp = self.work / "mcp"
        mcp.mkdir()
        manifest = builder.load(builder.ROOT / "mcp/stock-api/mcp.server.json")
        manifest["entry"] = {"command": "runtime/stock-api-mcp.ps1", "args": []}
        (mcp / "mcp.server.json").write_text(json.dumps(manifest), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "must use the direct JavaScript entry"):
            builder.check_manifests(art, mcp)

    def test_reject_outside_or_existing_output(self):
        for path in (self.work / "outside", builder.ROOT / "out"):
            result = subprocess.run([sys.executable, __file__.replace("test_build_stock", "build_stock"),
                                     "--output", str(path)], capture_output=True)
            self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.work / "outside").exists())


if __name__ == "__main__":
    unittest.main()
