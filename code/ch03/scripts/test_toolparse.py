"""Offline checks on raw model output, including splits within tags."""
import json
import unittest
from toolparse import ToolCallParser, OPEN, CLOSE

def collect(parts):
    p = ToolCallParser()
    events = [p.feed(part) for part in parts] + [p.close()]
    return ("".join(t for t, _ in events), [c for _, cs in events for c in cs])

class Parse(unittest.TestCase):
    def test_splits(self):
        call = {"name": "show", "arguments": {"s": 'a" </tool_call> \\'}}
        block = OPEN + json.dumps(call) + CLOSE
        raw = "before" + block + block + "after"
        for i in range(len(raw) + 1):
            self.assertEqual(collect([raw[:i], raw[i:]]),
                             ("beforeafter", [call, call]))
        self.assertEqual(collect(raw), ("beforeafter", [call, call]))

    def test_bad_calls_stay_text(self):
        for body in ["42", "[]", "{}", "bad", '{"name":1,"arguments":{}}',
                     '{"name":"x","arguments":[]}', '{"name":"x"}']:
            raw = OPEN + body + CLOSE
            self.assertEqual(collect(raw), (raw, []))
        for raw in ["<tool", OPEN + '{"name":"show"', OPEN + '"unfinished']:
            self.assertEqual(collect(raw), (raw, []))

if __name__ == "__main__":
    unittest.main()
