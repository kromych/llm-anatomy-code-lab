"""Run with NumPy and no model download."""
import unittest
from unittest.mock import patch
import numpy as np
import cached
import forward
import sample

class Steps(unittest.TestCase):
    def test_positions(self):
        for n in (0, 1, 2, 64):
            with patch.object(cached, "step", return_value=np.array([0, 1])) as f:
                ids = cached.generate([8, 9, 7], n, {}, {})
            self.assertEqual(ids, [8, 9, 7] + [1] * n)
            spans = [(args[1], len(args[0])) for args, kwargs in f.call_args_list]
            self.assertEqual(spans, ([(0, 3)] if n else []) +
                             [(i + 2, 1) for i in range(1, n)])

    def test_ties(self):
        z = np.array([2., 2., 0.])
        for y in [sample.top_k(z, 1), sample.top_p(z, 0.4),
                  sample.temperature(z, 0)]:
            np.testing.assert_array_equal(sample.softmax(y), [1., 0., 0.])
        np.testing.assert_array_equal(sample.top_k(z, 2), [2., 2., -np.inf])

    def test_scale(self):
        h, scale = np.array([1., 1.]), np.array([2., 3.])
        np.testing.assert_array_equal(forward.rmsnorm(h, scale, 0.), scale)

if __name__ == "__main__":
    unittest.main()
