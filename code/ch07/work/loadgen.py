# loadgen.py -- time to first chunk and gaps in a one-line SSE stream
import json, statistics, sys, threading, time, urllib.request

URL = sys.argv[1] + "/chat/completions"     # e.g. http://127.0.0.1:8080/v1
N, C = int(sys.argv[2]), int(sys.argv[3])   # requests, concurrency
if min(N, C) < 1: raise SystemExit("use positive N and C")
BODY = json.dumps({"model": "default", "stream": True, "max_tokens": 128,
    "messages": [{"role": "user", "content": "Count to fifty."}]}).encode()
lock, ttft, gaps, out, left = threading.Lock(), [], [], [0], [N]
errors = []
TEXT = ("content", "reasoning_content", "reasoning")   # answer, thinking

def one():
    req = urllib.request.Request(URL, BODY,
                                 {"Content-Type": "application/json"})
    t0 = time.perf_counter(); last = None
    with urllib.request.urlopen(req, timeout=300) as resp:
        for line in resp:                    # server-sent events
            if not line.startswith(b"data:"): continue
            data = line[5:].strip()
            if data == b"[DONE]": break
            choices = json.loads(data)["choices"]
            if not choices: continue         # final usage chunk
            delta = choices[0]["delta"]
            if not any(delta.get(key) for key in TEXT):
                continue
            now = time.perf_counter()
            with lock:
                if last is None: ttft.append(now - t0)
                else: gaps.append(now - last)
                out[0] += 1
            last = now
        else:
            raise ValueError("missing [DONE]")
    if last is None: raise ValueError("empty stream")

def worker():
    while True:
        with lock:
            if left[0] == 0: return
            left[0] -= 1
        try:
            one()
        except Exception as e:
            with lock: errors.append(e)

start = time.perf_counter()
pool = [threading.Thread(target=worker) for _ in range(C)]
for th in pool: th.start()
for th in pool: th.join()
wall = time.perf_counter() - start
if errors: raise SystemExit(f"{len(errors)} failed, first: {errors[0]}")

def q(v, p):
    if len(v) < 2: return "n/a"
    x = statistics.quantiles(v, n=100, method="exclusive")[p - 1]
    return f"{1000 * x:.1f}"

print(f"{N / wall:.2f} requests/s, {out[0] / wall:.1f} chunks/s")
print(f"TTFT ms: p50 {q(ttft, 50)}  p90 {q(ttft, 90)}")
print(f"gap  ms: p50 {q(gaps, 50)}  p99 {q(gaps, 99)}")
