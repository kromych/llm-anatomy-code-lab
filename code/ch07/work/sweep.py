"""Write the measurements and the coordinates of the load figure.
From the book root, run
python3 code/ch07/work/sweep.py code/ch07/work/sweep.json figures/ch07-load.tex
"""
import json
from pathlib import Path
import statistics as st
import sys
import sim


def stats(rows):
    lag = [r["first"] - r["arr"] for r in rows]
    gaps = [(r["end"] - r["first"]) / (r["o"] - 1) for r in rows]
    span = max(r["end"] for r in rows) - min(r["arr"] for r in rows)
    return dict(p50=st.median(lag), p90=st.quantiles(lag, n=10)[8],
                tpot=st.mean(gaps), thr=sum(r["o"] for r in rows) / span,
                e2e=st.mean(r["end"] - r["arr"] for r in rows))


def main(output, figure):
    rates = [1, *range(2, 29, 2)]
    cases = dict(static16=sim.static, static64=lambda r: sim.static(r, 64),
                 cont=sim.continuous)
    data = {name: [(r, stats(run(sim.workload(2000, r)))) for r in rates]
            for name, run in cases.items()}
    Path(output).write_text(json.dumps(data) + "\n")
    points = [" ".join(f"({r},{v[key]:.4g})" for r, v in data[name])
              for key in ("thr", "p50")
              for name in ("cont", "static64", "static16")]
    template = Path(__file__).with_name("load-plot.tex.in").read_text()
    Path(figure).write_text(template % tuple(points))


if __name__ == "__main__":
    main(*sys.argv[1:])
