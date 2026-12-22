# stread.py -- inspect a safetensors file or URL (Algorithm S)
#   python3 stread.py SRC             list the tensors
#   python3 stread.py SRC NAME [K]    print K values of tensor NAME
import json, struct, sys
from stlib import read, decode

src = sys.argv[1]
if src.startswith("hf:"):                       # hf:REPO/FILE shorthand
    repo, _, name = src[3:].rpartition("/")
    src = f"https://huggingface.co/{repo}/resolve/main/{name}"
(n,) = struct.unpack("<Q", read(src, 0, 8))          # S1
header = json.loads(read(src, 8, n))                  # S2
meta = header.pop("__metadata__", {})
if len(sys.argv) == 2:
    print(f"header: {n} bytes, metadata: {meta}")
    for name in sorted(header, key=lambda k: header[k]["data_offsets"]):
        t = header[name]
        b, e = t["data_offsets"]
        print(f"{name:44} {t['dtype']:5} {str(t['shape']):13} {e - b:>9}")
else:
    t = header[sys.argv[2]]                           # S3
    k = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    size = {"F32": 4, "F16": 2, "BF16": 2}[t["dtype"]]
    b, e = t["data_offsets"]
    if b < 0 or not 0 < k * size <= e - b:
        raise ValueError("K outside tensor")
    begin = 8 + n + b                                 # S5
    print(decode(read(src, begin, k * size), t["dtype"]))   # S5, S6
