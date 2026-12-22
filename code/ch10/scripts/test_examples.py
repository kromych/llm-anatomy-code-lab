"""Offline checks. No server or model required."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import patch

from rag import passages_of


class Passages(unittest.TestCase):
    def test_long_line(self):
        text = "x" * 600 + "--alias"
        self.assertEqual(passages_of("# Title\n\n" + text, 600),
                         ["Title\n" + "x" * 600, "Title\n--alias"])

    def test_body_limit(self):
        body = "abc\nabcde\nz"
        for n in range(1, len(body) + 1):
            rows = passages_of("# H\n" + body, n)
            self.assertTrue(all(r.startswith("H\n") and 0 < len(r[2:]) <= n
                                for r in rows))
            self.assertEqual("".join(r[2:] for r in rows), body)
        self.assertEqual(passages_of("# H\nab\n\n# I\ncd", 4),
                         ["H\nab\n", "I\ncd"])
        with self.assertRaises(ValueError):
            passages_of(body, 0)


class Reports(unittest.TestCase):
    def report(self, script, kind, opener):
        p = str(Path(__file__).with_name(script))
        with patch.object(sys, "argv", [p, "http://example.test", kind]), \
                patch("urllib.request.urlopen", side_effect=opener), \
                redirect_stdout(io.StringIO()) as out:
            runpy.run_path(p)
        return out.getvalue()

    def test_origin(self):
        origins = iter(["http://example.com", "*", None, "https://other.test"])

        def opener(req, **kwargs):
            resp = io.BytesIO(b'{"models":[]}')
            resp.status, resp.headers = 200, {}
            if req.get_method() == "OPTIONS":
                self.assertEqual(req.get_header("Origin"), "http://example.com")
                origin = next(origins)
                if origin:
                    resp.headers["Access-Control-Allow-Origin"] = origin
            else:
                self.assertIsNone(req.get_header("Origin"))
            return resp

        result = self.report("visitor.py", "ollama", opener)
        self.assertIn("200  echo ", result)
        self.assertEqual(result.count("no echo"), 3)
        self.assertNotIn("page", result)

    def test_behavior_labels(self):
        def opener(req, **kwargs):
            return io.BytesIO(b'{"usage":{"prompt_tokens_details":'
                              b'{"cached_tokens":0}}}')

        result = self.report("conform.py", "qwen3", opener)
        self.assertIn("UNSEEN t_cached", result)
        self.assertIn("UNSEEN t_seed", result)
        self.assertIn("FAIL t_basic", result)


if __name__ == "__main__":
    unittest.main()
