# stlib.py -- bounded reads for stread.py and ggufread.py
import re, struct, urllib.request

LIMIT = 100_000_000

def exact(f, n):
    if not 0 <= n <= LIMIT:
        raise ValueError("invalid read length")
    buf = f.read(n)
    if len(buf) != n:
        raise EOFError(f"expected {n} bytes, received {len(buf)}")
    return buf

def read(src, start, n, prefix=False):
    """Read n bytes. A remote prefix may end at the file's last byte."""
    if start < 0 or not 0 < n <= LIMIT:
        raise ValueError("invalid range")
    if not src.startswith(("http://", "https://")):
        with open(src, "rb") as f:
            f.seek(start)
            return exact(f, n)
    last = start + n - 1
    rng = {"Range": f"bytes={start}-{last}"}
    req = urllib.request.Request(src, headers=rng)
    with urllib.request.urlopen(req, timeout=30) as resp:
        cr = resp.headers.get("Content-Range", "")
        m = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+|\*)", cr)
        if resp.status != 206 or not m:
            raise ValueError("expected 206 with a Content-Range")
        if m[3] != "*":
            size = int(m[3])
            if prefix:
                last = min(last, size - 1)
            if last >= size or last < start:
                raise ValueError("range outside file")
        if int(m[1]) != start or int(m[2]) != last:
            raise ValueError("wrong byte range")
        return exact(resp, last - start + 1)

def decode(raw, dtype):
    """Little-endian bytes -> floats (F32, F16 and BF16 only)."""
    if dtype == "F32":
        return list(struct.unpack(f"<{len(raw) // 4}f", raw))
    if dtype == "F16":
        return list(struct.unpack(f"<{len(raw) // 2}e", raw))
    if dtype == "BF16":                  # the upper half of a float32
        return [struct.unpack("<f", struct.pack("<I", u << 16))[0]
                for u in struct.unpack(f"<{len(raw) // 2}H", raw)]
    raise ValueError(f"cannot decode {dtype}")
