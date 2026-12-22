"""Check row order and scale without NumPy, PEFT, or model downloads."""
import io
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent

def matrices(path):
    f = io.BytesIO(path.read_bytes())
    def get(fmt):
        return struct.unpack("<" + fmt, f.read(struct.calcsize("<" + fmt)))[0]
    def string():
        return f.read(get("Q")).decode()
    assert f.read(4) == b"GGUF" and get("I") == 3
    count, meta = get("Q"), get("Q")
    info = {}
    for _ in range(meta):
        key, kind = string(), get("I")
        info[key] = string() if kind == 8 else get("f")
    entries = {}
    for _ in range(count):
        name = string()
        assert get("I") == 2
        cols, rows = get("Q"), get("Q")
        assert get("I") == 0
        entries[name] = (rows, cols, get("Q"))
    start = (f.tell() + 31) // 32 * 32
    result = {}
    for name, (rows, cols, offset) in entries.items():
        f.seek(start + offset)
        result[name] = [struct.unpack(f"<{cols}f", f.read(cols * 4))
                        for _ in range(rows)]
    return info["adapter.lora.alpha"], result

class Conversion(unittest.TestCase):
    def test_order_and_scale(self):
        for rank in [1, 2]:
            with tempfile.TemporaryDirectory() as temp:
                d = Path(temp)
                (d / "adapter_config.json").write_text(
                    json.dumps({"lora_alpha": 2 * rank, "r": rank}))
                header, data = {}, bytearray()
                expected = {}
                for key, rows in [("q", 576), ("k", 192), ("v", 192)]:
                    for ab, shape in [("A", (rank, 576)), ("B", (rows, rank))]:
                        name = f"model.layers.0.self_attn.{key}_proj.lora_{ab}.weight"
                        values = [tuple(i + 1000 * j for j in range(shape[1]))
                                  for i in range(shape[0])]
                        begin = len(data)
                        for row in values:
                            data.extend(struct.pack(f"<{len(row)}f", *row))
                        header[name] = {"dtype": "F32", "shape": shape,
                                        "data_offsets": [begin, len(data)]}
                        if ab == "B" and key in ("q", "k"):
                            order = [i // 64 * 64 + i % 64 // 2 + i % 2 * 32
                                     for i in range(rows)]
                            values = [values[i] for i in order]
                        expected[f"blk.0.attn_{key}.weight.lora_{ab.lower()}"] = values
                raw = json.dumps(header).encode()
                (d / "adapter_model.safetensors").write_bytes(
                    struct.pack("<Q", len(raw)) + raw + data)
                gguf = d / "adapter.gguf"
                subprocess.run([sys.executable, HERE / "lora2gguf.py", d, gguf],
                               check=True, capture_output=True)
                alpha, actual = matrices(gguf)
                self.assertEqual(actual, expected)
                self.assertEqual(alpha / rank, 2)

if __name__ == "__main__":
    unittest.main()
