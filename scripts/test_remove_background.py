"""Verify the shipped credential boundary and the Photoroom HTTP/PNG contract."""

import base64
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile
import unittest
import zipfile
import zlib

from build_examples import ROOT, build_one, stage


def fixture_png(pixels):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 3, 1, 8, 6, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(b"\0" + bytes(pixels))) + chunk(b"IEND", b""))


@unittest.skipUnless(os.name == "nt", "Windows PowerShell and GDI+ required")
class BackgroundRemoval(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = ROOT / ".tmp"
        if scratch.resolve() != scratch:
            raise ValueError("Refusing to stage outside repository")
        scratch.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=scratch)
        cls.addClassCleanup(tmp.cleanup)
        cls.work = Path(tmp.name)
        stage(ROOT / "shared", cls.work / "helpers")
        build_one("arts", "remove-bg", cls.work, cls.work, cls.work / "helpers", None, None)
        cls.package = cls.work / "unpacked"
        with zipfile.ZipFile(cls.work / "custom-remove-bg-cloud.zip") as archive:
            archive.extractall(cls.package)
        cls.entry = json.loads((cls.package / "art.runtime.json").read_text(encoding="utf-8"))["entry"]
        # A non-white background with an intermediate edge alpha. This is a
        # transport fixture, not evidence that the remote algorithm segments it.
        cls.source = fixture_png([12, 144, 72, 255, 24, 132, 71, 255, 202, 44, 80, 255])
        cls.cutout = fixture_png([12, 144, 72, 0, 24, 132, 71, 117, 202, 44, 80, 255])
        (cls.work / "foreground-source.png").write_bytes(cls.source)
        (cls.work / "segmentation-result.png").write_bytes(cls.cutout)

    def run_art(self, input_value, **extra):
        request = {"inputs": {"input": input_value}, "context": {"tempDir": str(self.work)}, **extra}
        result = subprocess.run([self.entry["command"], *self.entry["args"]], cwd=self.package,
                                input=json.dumps(request), encoding="utf-8", capture_output=True,
                                check=True, timeout=15)
        self.assertEqual(result.stderr, "")
        self.assertNotIn("fixture-only", result.stdout)
        return json.loads(result.stdout)

    def test_api_key_must_come_from_broker_not_plain_parameters(self):
        data = "data:image/png;base64," + base64.b64encode(self.source).decode("ascii")
        result = self.run_art(data, params={"photoroom_api_key": "fixture-only"})
        self.assertEqual(result["error"]["code"], "remove_bg_credential_missing")

    def test_url_path_and_mismatched_magic_are_rejected_before_upload(self):
        context = {"tempDir": str(self.work),
                   "credentials": [{"name": "photoroom_api_key", "value": "fixture-only"}]}
        for value in (str(self.work / "foreground-source.png"), "https://example.test/a.png",
                      "data:image/jpeg;base64," + base64.b64encode(self.source).decode("ascii")):
            with self.subTest(value=value[:32]):
                result = self.run_art(value, context=context)
                self.assertEqual(result["error"]["code"], "remove_bg_failed")
                self.assertRegex(result["error"]["message"], "paths and external URLs|declared image format")

    def test_multipart_provider_response_and_errors(self):
        result = subprocess.run([self.entry["command"], "-NoProfile", "-ExecutionPolicy", "Bypass",
                                 "-File", str(ROOT / "tests/photoroom-http-fixture.ps1"),
                                 str(self.package / "runtime"), str(self.work)],
                                cwd=self.package, encoding="utf-8", capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual((self.work / "cutout-1.png").read_bytes(), self.cutout)
        self.assertNotEqual(self.source, self.cutout)
