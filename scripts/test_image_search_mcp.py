"""Verify both packaged Brave clients against the provider's JSON/HTTP contract."""

from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
from threading import Thread
import unittest
from urllib.parse import parse_qs, urlsplit
import zipfile

from build_examples import ROOT, build_one


class ImageSearchMcp(unittest.TestCase):
    def test_selects_images_not_source_pages_and_refuses_redirects(self):
        requests = []
        token = "trial-brave-key"
        article = "https://example.test/article"
        original = "https://cdn.example.test/photo.png"
        thumbnail = "https://thumb.example.test/thumb.jpg"

        class Fixture(BaseHTTPRequestHandler):
            def do_GET(self):
                request = urlsplit(self.path)
                query = parse_qs(request.query)
                requests.append((request.path, query, self.headers.get("X-Subscription-Token")))
                kind = query.get("q", [""])[0]
                if kind == "redirect":
                    self.send_response(302)
                    self.send_header("Location",
                                     f"http://127.0.0.1:{self.server.server_port}/unexpected")
                    body = b""
                elif kind in ("invalid", "forbidden", "limited"):
                    self.send_response({"invalid": 401, "forbidden": 403, "limited": 429}[kind])
                    body = b'{"detail":"untrusted-provider-error"}'
                else:
                    self.send_response(200)
                    body = json.dumps({"results": [
                        {"url": article, "source": "example.test", "properties": {"url": original},
                         "thumbnail": {"src": thumbnail}},
                        {"url": article + "/thumbnail-only", "thumbnail": {"src": thumbnail}},
                        {"url": article + "/no-image"},
                    ]}).encode()
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, _format, *args):
                pass

        scratch = ROOT / ".tmp"
        self.assertEqual(scratch.resolve(), scratch)
        scratch.mkdir(exist_ok=True)
        node = shutil.which("node")
        versions = ([("node", [node, "runtime/image-search-mcp.mjs"])] if node else [])
        if os.name == "nt":
            versions.append(("powershell", ["powershell.exe", "-NoProfile", "-ExecutionPolicy",
                                            "Bypass", "-File", "runtime/image-search-mcp.ps1"]))
        if not versions:
            self.skipTest("Node.js or Windows PowerShell required")
        with tempfile.TemporaryDirectory(dir=scratch) as temp, HTTPServer(("127.0.0.1", 0), Fixture) as server:
            root = Path(temp)
            build_one("mcp-servers", "image-search", root, root, None, None, None)
            package = root / "unpacked"
            with zipfile.ZipFile(root / "neuro-image-search.zip") as archive:
                archive.extractall(package)
            worker = Thread(target=server.serve_forever)
            worker.start()
            try:
                path = "/res/v1/images/search"
                endpoint = f"http://127.0.0.1:{server.server_port}{path}"
                env = dict(os.environ, BRAVE_API_KEY=token, LOOM_IMAGE_SEARCH_ENDPOINT_OVERRIDE=endpoint)
                for name, command in versions:
                    with self.subTest(runtime=name):
                        requests.clear()
                        queries = ("images", "redirect", "invalid", "forbidden", "limited")
                        lines = [json.dumps({"jsonrpc": "2.0", "id": i, "method": "tools/call",
                                             "params": {"name": "brave_image_search",
                                                        "arguments": {"query": q, "count": 3}}})
                                 for i, q in enumerate(queries, 1)]
                        run = subprocess.run(command, cwd=package, input="\n".join(lines) + "\n",
                                             env=env, encoding="utf-8", capture_output=True,
                                             check=True, timeout=30)
                        self.assertEqual(run.stderr, "")
                        self.assertNotIn(token, run.stdout)
                        self.assertNotIn("untrusted-provider-error", run.stdout)
                        reply, redirect, invalid, forbidden, limited = [
                            json.loads(line) for line in run.stdout.splitlines()
                        ]
                        structured = reply["result"]["structuredContent"]
                        self.assertEqual(structured["count"], 2)
                        candidates = structured["candidates"]
                        self.assertEqual([x["imageUrl"] for x in candidates], [original, thumbnail])
                        self.assertEqual([x["sourcePageUrl"] for x in candidates],
                                         [article, article + "/thumbnail-only"])
                        self.assertIn("redirect", redirect["error"]["message"].lower())
                        self.assertIn("Brave API Key", invalid["error"]["message"])
                        self.assertIn("Image Search", forbidden["error"]["message"])
                        self.assertIn("rate limit", limited["error"]["message"])
                        self.assertEqual(requests, [(path, {"q": [q], "count": ["3"],
                                                            "safesearch": ["strict"]}, token)
                                                    for q in queries])
            finally:
                server.shutdown()
                worker.join()
