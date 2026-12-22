"""Recompute the published statistics without Inspect or a model."""
import csv
import io
import math
from pathlib import Path
from statistics import mean
from analyze import mcnemar_p, pass_at_k, plurality, vote_records

results = Path(__file__).parent / "results"
def rows(name):
    return list(csv.DictReader((results / name).read_text().splitlines()))

counts = [int(r["correct"]) for r in rows("counts.csv")]
assert len(counts) == 100 and sum(c >= 6 for c in counts) == 53
for r in rows("passk.csv"):
    k = int(r["k"])
    assert f"{mean(pass_at_k(10, c, k) for c in counts):.3f}" == r["pass_at_k"]
for n in range(1, 15):
    for c in range(n + 1):
        for k in range(1, n + 1):
            expected = 1 - math.comb(n-c, k) / math.comb(n, k)
            assert math.isclose(pass_at_k(n, c, k), expected)
for r in rows("quant.csv"):
    if r["mcnemar_p"]:
        p = mcnemar_p(int(r["b_lost"]), int(r["c_gained"]))
        assert p > 0 and f"{p:.6g}" == r["mcnemar_p"]
assert math.isclose(mcnemar_p(268, 97), 1.179067e-19, rel_tol=1e-6)
assert mcnemar_p(0, 0) == 1
assert plurality("8888777999") == "8"
assert plurality(["9", "8"]) == "9"
assert plurality(["2", "2.0", "5", "5"]) == "5"
stream = io.StringIO()
data = {seed: {1: (False, a, "2"), 2: (True, "2.0", "2")}
        for seed, a in [(1, "none"), (3, "2"), (5, "missing")]}
assert vote_records(data, stream) == 1
records = list(csv.DictReader(io.StringIO(stream.getvalue())))
assert records[0]["winner"] == "" and records[1]["seed"] == "3"
assert records[-1]["winner"] == "2.0"
print("Archive, exact paired tests, pass@k and vote fixtures agree")
