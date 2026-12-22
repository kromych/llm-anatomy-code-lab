"""Offline checks for both checkpoint readers. Run with python3 test_ranges.py."""
import io
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import patch

from stlib import LIMIT, read

URL = "https://example.invalid/sample"

class Reply(io.BytesIO):
    def __init__(self, status, cr, data):
        super().__init__(data)
        self.status = status
        self.headers = {"Content-Range": cr}
        self.requests = []

    def read(self, n=-1):
        assert n >= 0
        self.requests.append(n)
        return super().read(n)

class Ranges(unittest.TestCase):
    def test_exact(self):
        reply = Reply(206, "bytes 4-6/8", b"abc")
        with patch("urllib.request.urlopen", return_value=reply) as send:
            self.assertEqual(read(URL, 4, 3), b"abc")
            self.assertEqual(send.call_args.args[0].get_header("Range"),
                             "bytes=4-6")
        self.assertEqual(reply.requests, [3])

    def test_short_gguf_prefix(self):
        reply = Reply(206, "bytes 0-3/4", b"GGUF")
        with patch("urllib.request.urlopen", return_value=reply):
            self.assertEqual(read(URL, 0, 1 << 24, prefix=True), b"GGUF")
        self.assertEqual(reply.requests, [4])

    def test_bad_reply_rejected_before_reading(self):
        for status, cr in ((200, ""), (206, ""), (206, "bytes 3-5/9"),
                           (206, "bytes 4-5/9"), (206, "bytes 4-6/6")):
            reply = Reply(status, cr, b"xyz")
            with patch("urllib.request.urlopen", return_value=reply):
                with self.assertRaises(ValueError):
                    read(URL, 4, 3)
            self.assertEqual(reply.requests, [])

    def test_other_demos_reject_ignored_range(self):
        scripts = Path(__file__).resolve().parent
        fetch = scripts.parents[1] / "ch04" / "fetch.py"
        for path, args in ((scripts / "st_header.py", [URL]),
                           (scripts / "st_tensor.py", [URL, "weight", "3"]),
                           (fetch, ["."])):
            reply = Reply(200, "", b"ignored")
            with self.subTest(script=path.name), \
                    patch.object(sys, "argv", [str(path), *args]), \
                    patch.object(sys, "path", sys.path.copy()), \
                    patch("urllib.request.urlopen", return_value=reply):
                with self.assertRaisesRegex(ValueError, "206"):
                    runpy.run_path(str(path))
                self.assertEqual(reply.requests, [])

    def test_limits_and_short_body(self):
        reply = Reply(206, "bytes 4-6/9", b"xy")
        with patch("urllib.request.urlopen", return_value=reply) as send:
            for size in (0, -1, LIMIT + 1, 2**64 - 1):
                with self.assertRaises(ValueError):
                    read(URL, 0, size)
            send.assert_not_called()
            with self.assertRaises(EOFError):
                read(URL, 4, 3)

if __name__ == "__main__":
    unittest.main()
