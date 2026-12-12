"""Use the staged Windows Art entrypoint, not a second implementation."""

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


def png(width, height, alpha, level=0):
    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    pixel = bytes((0x40, 0x80, 0xC0, alpha))
    scanline = b"\0" + pixel * width
    header = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(scanline * height, level)) + chunk(b"IEND", b""))


def first_png_pixel(data):
    offset = 8
    compressed = bytearray()
    while offset < len(data):
        length, tag = struct.unpack_from(">I4s", data, offset)
        if tag == b"IHDR":
            assert data[offset + 16:offset + 18] == b"\x08\x06"
        if tag == b"IDAT":
            compressed.extend(data[offset + 8:offset + 8 + length])
        offset += 12 + length
    # First pixel has no neighbours regardless of the PNG filter.
    return zlib.decompress(compressed)[1:5]


@unittest.skipUnless(os.name == "nt", "Windows PowerShell and GDI+ required")
class ImageCompression(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        scratch = ROOT / ".tmp"
        cls.assert_scratch_local(scratch)
        scratch.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=scratch)
        cls.addClassCleanup(tmp.cleanup)
        cls.work = Path(tmp.name)
        stage(ROOT / "shared", cls.work / "helpers")
        build_one("arts", "image-compress", cls.work, cls.work, cls.work / "helpers", None, None)
        unpacked = cls.work / "unpacked"
        with zipfile.ZipFile(cls.work / "custom-1770146354922.zip") as archive:
            archive.extractall(unpacked)
        cls.package = unpacked
        cls.manifest = json.loads((unpacked / "art.runtime.json").read_text(encoding="utf-8"))

    @staticmethod
    def assert_scratch_local(scratch):
        if scratch.resolve() != scratch:
            raise ValueError("Refusing to stage outside repository")

    def run_art(self, source, **params):
        command = self.manifest["entry"]
        request = {
            "inputs": {"input": "data:image/png;base64," + base64.b64encode(source).decode("ascii")},
            "params": params,
            "context": {"tempDir": str(self.work)},
        }
        result = subprocess.run([command["command"], *command["args"]], cwd=self.package,
                                input=json.dumps(request), encoding="utf-8", capture_output=True,
                                check=True, timeout=20)
        self.assertEqual(result.stderr, "")
        return json.loads(result.stdout)

    def successful(self, source, **params):
        response = self.run_art(source, **params)
        self.assertEqual(response["status"], "success", response)
        result = response["output"]
        content = Path(result["output_path"]).read_bytes()
        self.assertEqual(result["originalBytes"], len(source))
        self.assertEqual(result["outputBytes"], len(content))
        self.assertEqual(result["bytesSaved"], len(source) - len(content))
        return result, content

    def test_lossless_png_reduces_bytes_and_preserves_partial_alpha(self):
        result, content = self.successful(png(96, 64, 117), lossless=True)
        self.assertEqual(result["compression"], "png")
        self.assertGreater(result["bytesSaved"], 0)
        self.assertEqual((result["width"], result["height"]), (96, 64))
        self.assertEqual(first_png_pixel(content), bytes((0x40, 0x80, 0xC0, 117)))

    def test_opaque_lossy_encoding_outputs_jpeg(self):
        result, content = self.successful(png(96, 64, 255), lossless=False, quality_num=70)
        self.assertEqual(result["compression"], "jpeg")
        self.assertFalse(result["lossless"])
        self.assertGreater(result["bytesSaved"], 0)
        self.assertEqual(content[:3], b"\xff\xd8\xff")

    def test_lossy_option_never_flattens_transparency(self):
        result, content = self.successful(png(96, 64, 117), lossless=False)
        self.assertEqual(result["compressionReason"], "transparency_preserved")
        self.assertTrue(result["lossless"])
        self.assertEqual(first_png_pixel(content), bytes((0x40, 0x80, 0xC0, 117)))

    def test_keeps_byte_identical_original_when_candidate_is_not_smaller(self):
        source = png(1, 1, 117, level=9)
        result, content = self.successful(source)
        self.assertEqual(result["compression"], "unchanged")
        self.assertEqual(result["compressionReason"], "not_smaller")
        self.assertEqual(result["bytesSaved"], 0)
        self.assertEqual(content, source)

    def test_rejects_bad_options_and_oversized_dimensions(self):
        invalid = self.run_art(png(1, 1, 255), lossless="false", quality_num=200)
        self.assertEqual(invalid["error"]["code"], "image_compress_failed")
        sized = self.run_art(png(4097, 4096, 255, level=9))
        self.assertEqual(sized["error"]["code"], "image_compress_failed")
        self.assertIn("megapixel", sized["error"]["message"])


if __name__ == "__main__":
    unittest.main()
