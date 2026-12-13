"""Checks on scripts/fetch_aemo_traces.py against a local web server: a good file is kept and
recorded, a wrong hash is refused, a 403 stops the run with exit code 3, and --max-files limits a
batch. Also checks that the committed list is well formed (45 zips, 24,308,651,105 bytes).

Run with: python3 -m unittest discover -s tests
"""
import csv
import hashlib
import http.server
import json
import sys
import tempfile
import threading
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import fetch_aemo_traces as fat  # noqa: E402

FILES = {"/a": b"a" * 3000, "/b": b"bb" * 2000, "/c": b"c" * 10, "/refused": b"r" * 5}


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/refused":
            self.send_error(403)
            return
        body = FILES.get(self.path)
        if body is None:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class Fetch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.dest = self.tmp / "out"
        # The script takes https URLs only; the test reads plain http from its own server.
        self._orig = fat.read_list
        fat.read_list = lambda p: [dict(r, url=r["url"].replace("https://local", self.base))
                                   for r in self._orig(p)]

    def tearDown(self):
        fat.read_list = self._orig

    def write_list(self, rows):
        p = self.tmp / "list.csv"
        with p.open("w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["file", "size", "sha256", "url"])
            for name, path, sha in rows:
                body = FILES.get(path, b"")
                w.writerow([name, len(body), sha or hashlib.sha256(body).hexdigest(), f"https://local{path}"])
        return p

    def test_good_files_kept_and_batched(self):
        lst = self.write_list([("A one.zip", "/a", None), ("B.zip", "/b", None)])
        rc = fat.main(["--list-file", str(lst), "--dest", str(self.dest), "--max-files", "1"])
        self.assertEqual(rc, 0)
        man = json.loads((self.dest / "manifest.json").read_text())
        self.assertEqual(man["files_held"], 1)
        self.assertFalse(man["complete"])
        rc = fat.main(["--list-file", str(lst), "--dest", str(self.dest)])
        self.assertEqual(rc, 0)
        man = json.loads((self.dest / "manifest.json").read_text())
        self.assertTrue(man["complete"])
        self.assertEqual((self.dest / "B.zip").read_bytes(), FILES["/b"])
        run = json.loads((self.dest / "last-run.json").read_text())
        self.assertEqual([f["file"] for f in run["fetched"]], ["B.zip"])

    def test_wrong_hash_refused(self):
        lst = self.write_list([("C.zip", "/c", "0" * 64)])
        rc = fat.main(["--list-file", str(lst), "--dest", str(self.dest)])
        self.assertEqual(rc, 1)
        self.assertFalse((self.dest / "C.zip").exists())
        self.assertFalse((self.dest / "C.zip.part").exists())

    def test_403_stops_with_code_3(self):
        lst = self.write_list([("R.zip", "/refused", "1" * 64), ("A.zip", "/a", None)])
        rc = fat.main(["--list-file", str(lst), "--dest", str(self.dest)])
        self.assertEqual(rc, 3)
        self.assertFalse((self.dest / "A.zip").exists())

    def test_unsafe_name_rejected(self):
        lst = self.write_list([("../x.zip", "/c", None)])
        with self.assertRaises(ValueError):
            self._orig(lst)


class CommittedList(unittest.TestCase):
    def test_list(self):
        rows = fat.read_list(fat.LIST)
        self.assertEqual(len(rows), 45)
        self.assertEqual(sum(r["size"] for r in rows), 24308651105)
        self.assertTrue(all(r["url"].startswith("https://www.aemo.com.au/") for r in rows))


if __name__ == "__main__":
    unittest.main()
