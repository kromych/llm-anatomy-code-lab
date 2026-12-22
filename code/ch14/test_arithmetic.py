"""Check exact decimals, the retained transcripts and fresh run isolation."""
import contextlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from calculator import calc_server as calc
import measure
import summarize


class Arithmetic(unittest.TestCase):
    def test_exact(self):
        for text, expected in [
            ("0.10000000000000001 - 0.1", "1/100000000000000000"),
            ("0.1 + 0.2", "3/10"),
            ("9007199254740993.0 - 9007199254740992", "1"),
            (".1_0e+0", "1/10"), ("355/113 - 22/7", "-1/791"),
            ("355//113 - 22//7", "0"), ("1e-400 * 1e400", "1")
        ]:
            self.assertEqual(calc.calculate(text).split(" = ")[1].split()[0],
                             expected)
        for text in ("True", "2j", "2 ^ 8", "f()", "9**9**9", "1e3001",
                     "1e-3001", "1e" + "9"*400, "9"*501, "1/0"):
            self.assertRaises(calc.CalcError, calc.calculate, text)

    def test_archive(self):
        output = subprocess.check_output([sys.executable, "-B", "summarize.py"],
                                         text=True)
        self.assertEqual(output.replace(chr(92), "/"),
                         Path("results-summary.txt").read_text())

    def test_fresh(self):
        def fake(*args):
            return "ANSWER: 0", 1, 0, 2, [{"role": "assistant", "content": "ANSWER: 0"}]
        sample = Path("calculator/results/ollama-native.jsonl")
        original = sample.read_bytes()
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "trial"
            argv = ["measure.py", "calculator/questions.json", "ollama",
                    "unused", "test", str(root), "--", "unused"]
            with patch.object(sys, "argv", argv), patch.object(measure, "Connection"), \
                 patch.object(measure, "mcp_tools"), patch.object(measure, "ask", fake), \
                 contextlib.redirect_stderr(io.StringIO()):
                measure.main()
                self.assertRaises(FileExistsError, measure.main)
            path = root / "results/data.jsonl"
            self.assertEqual(len(list(summarize.records(path))), 24)
            with contextlib.redirect_stdout(io.StringIO()):
                summarize.summarize(path)
            with path.open("a") as out:
                out.write(path.read_text().splitlines()[0] + "\n")
            self.assertRaisesRegex(ValueError, "duplicate", summarize.summarize, path)
        self.assertEqual(sample.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()
