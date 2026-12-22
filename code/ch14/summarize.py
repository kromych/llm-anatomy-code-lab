"""summarize.py: accuracy, turns and time per file and mode.

  python3 summarize.py                  # the archive
  python3 summarize.py DIRECTORY        # a fresh experiment
  python3 summarize.py FILE.jsonl ...   # selected results
Every record is graded again from its transcript with measure.py, using
the questions.json next to the results directory.
"""
import json, os, statistics, sys
from collections import defaultdict
from pathlib import Path
from measure import final_answer, grade

def reply(record):
    if record["transcript"][-1]["role"] == "error":     # engine failed
        return ""
    return record["transcript"][-1].get("content") or ""

def records(path):
    seen = set()
    with open(path, encoding="utf-8") as stream:
        for line in stream:
            r = json.loads(line)
            key = r["run"], r["id"], r["mode"]
            if key in seen:
                raise ValueError(f"{path}: duplicate record {key}")
            seen.add(key)
            yield r

def summarize(path):
    qfile = os.path.join(os.path.dirname(os.path.dirname(path)),
                         "questions.json")
    with open(qfile, encoding="utf-8") as stream:
        questions = {q["id"]: q for q in json.load(stream)}
    groups = defaultdict(list)
    for r in records(path):
        r["answer"] = final_answer(reply(r))
        r["correct"] = grade(questions[r["id"]], r["answer"])
        groups[r["mode"]].append(r)
    for mode, rs in groups.items():
        runs = sorted({r["run"] for r in rs})
        if len(rs) != len(runs) * len(questions):
            raise ValueError(f"{path}: incomplete {mode} run")
        per_run = [sum(r["correct"] for r in rs if r["run"] == k)
                   for k in runs]
        errors = sum(r["transcript"][-1]["role"] == "error" for r in rs)
        print("%s %s: correct %s of %d; no answer %d (%d errors); "
              "turns %.1f; "
              "calls %.1f; median %.1f s; mean %.1f s; tokens %.0f" % (
                  path, mode, "+".join(map(str, per_run)),
                  len(rs) // len(runs),
                  sum(r["answer"] is None for r in rs), errors,
                  statistics.mean(r["turns"] for r in rs),
                  statistics.mean(r["tool_calls"] for r in rs),
                  statistics.median(r["seconds"] for r in rs),
                  statistics.mean(r["seconds"] for r in rs),
                  statistics.mean(r["tokens"] for r in rs)))

if __name__ == "__main__":
    paths = []
    for path in map(Path, sys.argv[1:] or ["numbers/results", "calculator/results"]):
        paths.extend(sorted(path.rglob("*.jsonl")) if path.is_dir() else [path])
    if not paths or len({p.resolve() for p in paths}) != len(paths):
        sys.exit("expected distinct results files")
    for path in paths:
        summarize(path)
