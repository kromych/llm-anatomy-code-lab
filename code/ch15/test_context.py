"""A character-count toy instance of X7 and X8. No model is needed."""
import unittest


def assemble(prefix, history, current, budget):
    while True:
        request = prefix + history + [current]      # X7
        if sum(map(len, request)) <= budget:         # X8
            return request
        if not history:
            raise ValueError("protected part exceeds budget")
        history = history[1:]     # discard a complete old turn in this toy


class Context(unittest.TestCase):
    def test_rebuild(self):
        prefix = ["instructions", "tools"]
        budget = sum(map(len, prefix)) + 1
        self.assertRaises(ValueError, assemble, prefix, [], "long", budget)
        self.assertRaises(ValueError, assemble, prefix, ["old"], "long", budget)
        self.assertEqual(assemble(prefix, ["old", "again"], "?", budget),
                         ["instructions", "tools", "?"])
        self.assertEqual(prefix, ["instructions", "tools"])


if __name__ == "__main__":
    unittest.main()
