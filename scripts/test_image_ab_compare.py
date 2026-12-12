"""Verify the shipped Process Art preserves both inputs without recompositing."""

import base64
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from build_examples import ROOT, build_one, stage
from test_image_compression import png


@unittest.skipUnless(os.name == "nt", "Windows PowerShell required")
class ImageABCompare(unittest.TestCase):
    def test_exact_images_and_invalid_input(self):
        scratch = ROOT / ".tmp"
        self.assertEqual(scratch.resolve(), scratch)
        scratch.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=scratch) as temporary:
            root = Path(temporary)
            stage(ROOT / "shared", root / "helpers")
            build_one("arts", "image-ab-compare", root, root, root / "helpers", None, None)
            package = root / "arts" / "image-ab-compare"
            work = root / "execution"
            entry = json.loads((package / "art.runtime.json").read_text(encoding="utf-8"))["entry"]

            def execute(**inputs):
                result = subprocess.run(
                    [entry["command"], *entry["args"]], cwd=package, input=json.dumps({
                        "inputs": inputs, "context": {"tempDir": str(work)},
                    }), encoding="utf-8", capture_output=True, check=True, timeout=20,
                )
                self.assertEqual(result.stderr, "")
                return json.loads(result.stdout)

            def data_url(image):
                return "data:image/png;base64," + base64.b64encode(image).decode("ascii")

            a, b = png(2, 1, 200), png(1, 3, 60)
            response = execute(input=data_url(a), reference=data_url(b))
            self.assertEqual(response["status"], "success", response)
            outputs = response["output"]
            self.assertEqual(set(outputs), {"output", "comparison_image"})
            for name, image in [("output", a), ("comparison_image", b)]:
                path = Path(outputs[name]["output_path"])
                self.assertEqual(path.parent, work)
                self.assertEqual(path.read_bytes(), image)
            self.assertEqual(execute(input=data_url(a))["error"]["code"],
                             "image_compare_missing_input")
            outside = root / "not-from-runtime.png"
            outside.write_bytes(b)
            self.assertEqual(execute(input=data_url(a), reference=str(outside))["error"]["code"],
                             "image_compare_invalid_input")


if __name__ == "__main__":
    unittest.main()
