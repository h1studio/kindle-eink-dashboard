import copy
import http.client
import json
import os
from pathlib import Path
import secrets
import socket
import struct
import subprocess
import tempfile
import time
import unittest
import zlib

ROOT = Path(__file__).resolve().parents[1]


def render(data, device="k4", theme="light"):
    code = ("require $argv[1]; $d=json_decode(stream_get_contents(STDIN),true,32,JSON_THROW_ON_ERROR); "
            "echo \\KindleEink\\Renderer::render($d,$argv[2],$argv[3]);")
    return subprocess.run(
        ["php", "-r", code, str(ROOT / "server/src/Renderer.php"), device, theme],
        input=json.dumps(data).encode(), capture_output=True,
    )


def pixels(png):
    width, height, depth, color = struct.unpack(">IIBB", png[16:26])
    offset, parts = 8, []
    while offset < len(png):
        size = struct.unpack(">I", png[offset:offset + 4])[0]
        kind = png[offset + 4:offset + 8]
        body = png[offset + 8:offset + 8 + size]
        checksum = struct.unpack(">I", png[offset + 8 + size:offset + 12 + size])[0]
        assert zlib.crc32(kind + body) & 0xffffffff == checksum
        if kind == b"IDAT":
            parts.append(body)
        offset += size + 12
    return width, height, depth, color, zlib.decompress(b"".join(parts))


class RendererTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT / "server/sample.json").read_text())

    def test_sizes_grayscale_and_deterministic_screenshots(self):
        for device, size in {"k4": (600, 800), "pw2": (758, 1024), "pw3": (1072, 1448)}.items():
            with self.subTest(device=device):
                result = render(self.data, device)
                self.assertEqual(result.returncode, 0, result.stderr)
                width, height, depth, color, raw = pixels(result.stdout)
                self.assertEqual((width, height), size)
                self.assertEqual((depth, color), (8, 0))
                self.assertEqual(len(raw), height * (width + 1))
                self.assertEqual(result.stdout, (ROOT / "docs" / ("sample-" + device + ".png")).read_bytes())
                self.assertIn(b"\x00", raw)
                self.assertIn(b"\xff", raw)

    def test_dark_and_white_band(self):
        self.data["bottom_blank_px"] = 30
        result = render(self.data, theme="dark")
        self.assertEqual(result.returncode, 0, result.stderr)
        w, h, _, _, raw = pixels(result.stdout)
        for y in range(h - 30, h):
            row = raw[y * (w + 1):(y + 1) * (w + 1)]
            self.assertEqual(row, b"\0" + b"\xff" * w)
        self.assertEqual(raw[1], 0)

    def test_unprotected_endpoint_uses_sample_by_default(self):
        env = dict(os.environ, DASHBOARD_TOKEN="", DASHBOARD_DATA_FILE="")
        result = subprocess.run(
            ["php", str(ROOT / "server/public/image.php")],
            env=env, capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, (ROOT / "docs/sample-k4.png").read_bytes())

    def test_rejects_invalid_inputs(self):
        invalid = []
        for field, value in [("metrics", []), ("title", "X" * 27),
                             ("title", "nonascii \u2603"), ("bottom_blank_px", -1),
                             ("unknown", "not supported")]:
            d = copy.deepcopy(self.data)
            d[field] = value
            invalid.append(d)
        d = copy.deepcopy(self.data)
        d["table"]["rows"] = [["mismatch"]]
        invalid.append(d)
        for data in invalid:
            self.assertNotEqual(render(data).returncode, 0)
        self.assertNotEqual(render(self.data, "../k4").returncode, 0)
        self.assertNotEqual(render(self.data, theme="other").returncode, 0)


class EndpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            cls.port = sock.getsockname()[1]
        # Ephemeral synthetic credential; never a real service secret.
        cls.synthetic = secrets.token_urlsafe(32)
        cls.directory = tempfile.TemporaryDirectory()
        cls.data_path = Path(cls.directory.name) / "readings.json"
        cls.data_path.write_bytes((ROOT / "server/sample.json").read_bytes())
        env = dict(os.environ, DASHBOARD_TOKEN=cls.synthetic,
                   DASHBOARD_DATA_FILE=str(cls.data_path))
        cls.server = subprocess.Popen(
            ["php", "-S", f"127.0.0.1:{cls.port}", "-t", str(ROOT / "server/public")],
            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        for _ in range(100):
            if cls.server.poll() is not None:
                raise RuntimeError("Test server exited.")
            try:
                with socket.create_connection(("127.0.0.1", cls.port), timeout=.1):
                    return
            except OSError:
                time.sleep(.03)
        raise RuntimeError("Test server did not start.")

    @classmethod
    def tearDownClass(cls):
        cls.server.terminate()
        cls.server.wait(timeout=5)
        cls.directory.cleanup()

    def request(self, path, method="GET", headers=None):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        conn.request(method, path, headers=headers or {})
        response = conn.getresponse()
        answer = response.status, dict(response.getheaders()), response.read()
        conn.close()
        return answer

    def test_demo_cannot_read_configured_data_file(self):
        original = self.data_path.read_bytes()
        try:
            self.data_path.write_text('{"not":"valid dashboard data"}')
            status, headers, body = self.request("/demo.php?device=k4")
            self.assertEqual(self.request("/image.php", headers={"X-Dashboard-Token": self.synthetic})[0], 503)
        finally:
            self.data_path.write_bytes(original)
        self.assertEqual(status, 200)
        self.assertEqual(headers["Content-Type"], "image/png")
        self.assertEqual(body, (ROOT / "docs/sample-k4.png").read_bytes())

    def test_token_required_and_not_accepted_in_query(self):
        self.assertEqual(self.request("/image.php")[0], 401)
        self.assertEqual(self.request("/image.php?token=" + self.synthetic)[0], 401)
        self.assertEqual(self.request("/image.php", headers={"X-Dashboard-Token": "invalid"})[0], 401)
        status, _, body = self.request("/image.php", headers={"X-Dashboard-Token": self.synthetic})
        self.assertEqual(status, 200)
        self.assertEqual(body, (ROOT / "docs/sample-k4.png").read_bytes())

    def test_head_methods_and_bad_parameters(self):
        status, headers, body = self.request("/demo.php", method="HEAD")
        self.assertEqual(status, 200)
        self.assertEqual(body, b"")
        self.assertGreater(int(headers["Content-Length"]), 100)
        self.assertEqual(self.request("/demo.php", method="POST")[0], 405)
        for query in ("device=unknown", "device[]=k4", "theme=other"):
            self.assertEqual(self.request("/demo.php?" + query)[0], 400)

    def test_document_root_does_not_expose_source_or_data(self):
        for path in ("/sample.json", "/src/Renderer.php", "/data/private.json"):
            self.assertEqual(self.request(path)[0], 404)


if __name__ == "__main__":
    unittest.main()
