"""Compare the local converter with convert_lora_to_gguf.py --outtype f32.

Use the upstream gguf-py directory on PYTHONPATH. After checking the tensors,
serve both adapters on a single CPU slot and compare next-token distributions.
Usage: python3 check_gguf.py BASE.gguf LOCAL.gguf UPSTREAM.gguf [UNPERMUTED.gguf]
"""
import json
import math
import secrets
import subprocess
import sys
import time
import urllib.request
from gguf import GGUFReader

base, local, upstream = sys.argv[1:4]
paths = sys.argv[2:]
port = 18105
url = f"http://127.0.0.1:{port}"
key = secrets.token_hex(24)

def read_adapter(path):
    reader = GGUFReader(path)
    alpha = reader.get_field("adapter.lora.alpha").contents()
    tensors = {t.name: (list(t.shape), t.tensor_type, t.data.tobytes())
               for t in reader.tensors}
    return alpha, tensors

alpha, tensors = read_adapter(local)
if (alpha, tensors) != read_adapter(upstream) or not tensors:
    raise ValueError("adapters differ")
print(f"same alpha {alpha} and {len(tensors)} tensors (name, shape, type, bytes)")

def request(endpoint, body=None):
    req = urllib.request.Request(url + endpoint,
        data=None if body is None else json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)

def complete(country, scale, adapter=0, tokens=1, n_probs=49152):
    prompt = f"The capital of {country} is"
    ids = request("/tokenize", {"content": prompt, "add_special": False})["tokens"]
    reply = request("/completion", {
        "prompt": ids, "temperature": 0, "n_predict": tokens,
        "n_probs": n_probs, "cache_prompt": False,
        "lora": [{"id": i, "scale": scale if i == adapter else 0}
                 for i in range(len(paths))]})
    top = reply["completion_probabilities"][0]["top_logprobs"]
    dist = {t["id"]: math.exp(t["logprob"]) for t in top}
    if len(dist) != n_probs:
        raise ValueError(f"expected {n_probs} probabilities, got {len(dist)}")
    return reply["content"], dist

proc = subprocess.Popen(["llama-server", "-m", base, "--lora", ",".join(paths),
    "-ngl", "0", "-np", "1", "-c", "512",
    "--host", "127.0.0.1", "--port", str(port), "--api-key", key],
    stdout=sys.stderr)
try:
    for _ in range(200):
        if proc.poll() is not None:
            raise RuntimeError("server stopped")
        try:
            if request("/health").get("status") == "ok":
                break
        except OSError:
            pass
        time.sleep(0.1)
    else:
        raise TimeoutError("server did not start")
    if len(request("/lora-adapters")) != len(paths):
        raise ValueError("check adapter count")
    for country in ("France", "India", "Japan"):
        for scale in (0.5, 1):
            _, p = complete(country, scale, 0)
            _, q = complete(country, scale, 1)
            error = max(abs(p[k] - q[k]) for k in p)
            print(country, "scale", scale, "tokens", len(p),
                  "max absolute probability difference", error)
            if len(paths) == 3:
                _, old = complete(country, scale, 2)
                tv = sum(abs(p[k] - old[k]) for k in p) / 2
                print(f"  total variation from unpermuted adapter {tv:.6f}")
    for scale in (0, 0.125, 0.25, 0.5, 1, 2):
        text, p = complete("France", scale, tokens=6, n_probs=3)
        print(f"scale {scale:<5} p(top) {max(p.values()):.4f}  {text!r}")
finally:
    proc.terminate()
    proc.wait(timeout=15)
