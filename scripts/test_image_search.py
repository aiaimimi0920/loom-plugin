"""Verify that the packaged image-search runtime returns the chosen image, not its preview."""

import base64
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import subprocess
import tempfile
from threading import Thread
import unittest
import zipfile

from build_examples import ROOT, build_one, stage
from test_image_compression import png


@unittest.skipUnless(os.name == "nt", "Windows PowerShell required")
class ImageSearch(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / ".tmp"
        self.assertEqual(scratch.resolve(), scratch)
        scratch.mkdir(exist_ok=True)
        temporary = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        stage(ROOT / "shared", root / "helpers")
        build_one("arts", "image-search", root, root, root / "helpers", None, None)
        self.package = root / "extracted"
        with zipfile.ZipFile(root / "custom-image-search.zip") as archive:
            archive.extractall(self.package)
        self.entry = json.loads((self.package / "art.runtime.json").read_text(encoding="utf-8"))["entry"]
        manifest = json.loads((self.package / "manifest.json").read_text(encoding="utf-8"))
        self.params = {p["id"]: p["default"] for p in manifest["params"]}
        self.images = [self.data_url("image/png", png(2, 1, alpha)) for alpha in (255, 64)]

    @staticmethod
    def data_url(mime, data):
        return f"data:{mime};base64," + base64.b64encode(data).decode("ascii")

    def execute(self, items, *, allow_loopback=False, **overrides):
        request = {
            "params": dict(self.params, **overrides),
            "frameworkData": {"mcp": {"result": {"structuredContent": {"items": items}}}},
        }
        result = subprocess.run(
            [self.entry["command"], *self.entry["args"]], cwd=self.package, input=json.dumps(request),
            encoding="utf-8", capture_output=True, check=True, timeout=20,
            env=dict(os.environ, LOOM_IMAGE_SEARCH_ALLOW_LOOPBACK_IMAGES="1" if allow_loopback else "0"),
        )
        self.assertEqual(result.stderr, "")
        return json.loads(result.stdout)

    def test_numeric_result_index_selects_the_second_candidate(self):
        items = [{"title": f"Candidate {i + 1}", "properties": {"url": data}}
                 for i, data in enumerate(self.images)]
        for index in (0, 1):
            with self.subTest(index=index):
                response = self.execute(items, result_index=index)
                self.assertEqual(response["status"], "success", response)
                self.assertEqual([item["index"] for item in response["candidates"]], [0, 1])
                self.assertEqual(response["output"]["selectedCandidate"],
                                 response["candidates"][index]["id"])
                self.assertEqual(response["output"]["content"][0]["data"], self.images[index])

    def test_selected_identity_survives_reordering_and_fails_if_image_disappears(self):
        a, b = [{"title": name, "properties": {"url": data}}
                for name, data in zip(("A", "B"), self.images)]
        first = self.execute([a, b])
        token = first["candidates"][1]["id"]
        response = self.execute([b, a], result_index=1, result_candidate_id=token)
        self.assertEqual(response["status"], "success", response)
        self.assertEqual(response["candidates"][0]["id"], token)
        self.assertEqual(response["output"]["selectedCandidate"], token)
        self.assertEqual(response["output"]["content"][0]["data"], self.images[1])

        for items in ([a], [], [a, {"title": "B", "properties": {"url": self.images[0]}}]):
            with self.subTest(items=items):
                disappeared = self.execute(items, result_candidate_id=token)
                self.assertEqual(disappeared["status"], "error", disappeared)
                self.assertEqual(disappeared["error"]["code"], "image_candidate_unavailable")
                self.assertNotIn("output", disappeared)

    def test_unsupported_original_uses_its_own_compatible_thumbnail_or_is_omitted(self):
        # Container signatures suffice here: an Art cannot send these encodings as Otter previews.
        avif = self.data_url("image/avif", b"\x00\x00\x00\x18ftypavif\x00\x00\x00\x00avifmif1")
        mislabeled_webp = self.data_url("image/png", b"RIFF\x12\x00\x00\x00WEBP")
        response = self.execute([
            {"title": "Unsupported", "properties": {"url": mislabeled_webp}},
            {"title": "Has fallback", "properties": {"url": avif}, "thumbnailUrl": self.images[0]},
            {"title": "Original PNG", "properties": {"url": self.images[1]}},
        ])
        self.assertEqual(response["status"], "success", response)
        candidates = response["candidates"]
        self.assertEqual([item["title"] for item in candidates], ["Has fallback", "Original PNG"])
        self.assertEqual([item["imageUrl"] for item in candidates], self.images)
        self.assertTrue(candidates[0]["imageUrlSource"].endswith(".thumbnailUrl"), candidates[0])
        self.assertEqual(response["output"]["content"],
                         [{"type": "image", "data": self.images[0], "mimeType": "image/png"}])

    def test_http_candidate_checks_bytes_before_using_its_extensionless_preview(self):
        requests = []
        valid = png(2, 1, 255)

        class Fixture(BaseHTTPRequestHandler):
            def do_GET(self):
                requests.append(self.path)
                self.send_response(200)
                if self.path == "/wrong.png":
                    self.send_header("Content-Type", "image/png")
                    body = b"\x00\x00\x00\x18ftypavif\x00\x00\x00\x00avifmif1"
                else:
                    body = valid
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, _format, *args):
                pass

        with HTTPServer(("127.0.0.1", 0), Fixture) as server:
            worker = Thread(target=server.serve_forever)
            worker.start()
            try:
                root = f"http://127.0.0.1:{server.server_port}"
                response = self.execute([{"title": "HTTP fallback",
                                          "properties": {"url": root + "/wrong.png"},
                                          "thumbnailUrl": root + "/thumbnail"}], allow_loopback=True)
            finally:
                server.shutdown()
                worker.join()
        self.assertEqual(requests, ["/wrong.png", "/thumbnail"])
        self.assertEqual(response["status"], "success", response)
        self.assertEqual(response["candidates"][0]["sourceImageUrl"], root + "/thumbnail")
        self.assertEqual(response["output"]["content"],
                         [{"type": "image", "data": self.images[0], "mimeType": "image/png"}])
