"""Run offline with python3 -B code/ch07/work/test_work.py."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import call, patch

import sim


def request(output):
    return {"arr": 0, "p": 3, "o": output}


class Batches(unittest.TestCase):
    def test_previous_positions(self):
        for schedule in (sim.static, sim.continuous):
            for g in (1, 2, 3):
                with patch.object(sim, "step", wraps=sim.step) as step:
                    schedule([request(g)])
                    self.assertEqual(step.call_args_list,
                                     [call(3, 0)] +
                                     [call(1, 3 + i) for i in range(g - 1)])

    def test_capacity(self):
        sim.continuous([request(1)], kvcap=3)
        sim.continuous([request(2)], kvcap=4)
        for g, cap in ((3, 4), (1, 2)):
            with self.assertRaises(ValueError):
                sim.continuous([request(g)], kvcap=cap)

    def test_budget(self):
        with self.assertRaises(ValueError):
            sim.continuous([request(2), request(2)], budget=1, smax=2)
        for kw in (dict(smax=0), dict(budget=0)):
            with self.assertRaises(ValueError):
                sim.continuous([request(1)], **kw)

    def test_chunks(self):
        with patch.object(sim, "step", wraps=sim.step) as step:
            sim.continuous([request(2)], budget=2, smax=1)
            self.assertEqual(step.call_args_list,
                             [call(2, 0), call(1, 2), call(1, 3)])


class Stream(unittest.TestCase):
    def measure(self, data):
        p = str(Path(__file__).with_name("loadgen.py"))
        with patch.object(sys, "argv", [p, "http://example.test", "1", "1"]), \
                patch("urllib.request.urlopen", return_value=io.BytesIO(data)), \
                redirect_stdout(io.StringIO()) as out:
            runpy.run_path(p)
        return out.getvalue()

    def test_usage(self):
        data = (b'data: {"choices":[{"delta":{"content":"ok"}}]}\n\n'
                b'data: {"choices":[]}\n\n')
        self.assertIn("p99 n/a", self.measure(data + b"data: [DONE]\n\n"))
        with self.assertRaises(SystemExit):
            self.measure(data)
        with self.assertRaises(SystemExit):
            self.measure(b"data: [DONE]\n\n")


if __name__ == "__main__":
    unittest.main()
