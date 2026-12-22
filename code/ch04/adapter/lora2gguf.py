# lora2gguf.py ADAPTER_DIR OUT.gguf [MODEL_DIR] -- the adapter that PEFT wrote, as the
# GGUF file that llama.cpp loads with --lora (standard library only).
import json, re, struct, sys
from pathlib import Path

# The example uses SmolLM2-135M, whose configuration ships with the book.
model = (Path(sys.argv[3]) if len(sys.argv) > 3 else
         Path(__file__).resolve().parents[2] / "ch05" / "model")
cfg = json.loads((model / "config.json").read_text(encoding="utf8"))
if cfg["model_type"] != "llama" or cfg.get("rope_interleaved"):
    raise ValueError("expected a half-split Llama model")
nh = cfg["num_attention_heads"]
hd = cfg.get("head_dim", cfg["hidden_size"] // nh)
heads = {"q_proj": nh, "k_proj": cfg.get("num_key_value_heads", nh)}

def permute(raw, count, rank):
    """Interleave the two halves of each head of a query or key B."""
    stride = 4 * rank                   # one row of F32 values
    def row(i):
        return raw[i * stride:(i + 1) * stride]
    return b"".join(row(h * hd + j + half)
                    for h in range(count) for j in range(hd // 2)
                    for half in (0, hd // 2))


GGUF = {"q_proj": "attn_q", "k_proj": "attn_k", "v_proj": "attn_v",
        "o_proj": "attn_output", "gate_proj": "ffn_gate",
        "up_proj": "ffn_up", "down_proj": "ffn_down"}
ALIGN = 32

def gstr(s):
    return struct.pack("<Q", len(s)) + s.encode()

def text(key, value):                    # a key with a string, type 8
    return gstr(key) + struct.pack("<I", 8) + gstr(value)

config = json.load(open(sys.argv[1] + "/adapter_config.json"))
rank = config["r"]
if rank <= 0 or any(config.get(key) for key in
                    ("use_rslora", "use_dora", "rank_pattern", "alpha_pattern")):
    raise ValueError("expected ordinary LoRA with one rank and scale")
with open(sys.argv[1] + "/adapter_model.safetensors", "rb") as f:
    (n,) = struct.unpack("<Q", f.read(8))
    header, data = json.loads(f.read(n)), f.read()

tensors = []                             # (name, dimensions, bytes)
PEFT = re.compile(r"layers\.(\d+)\.\w+\.(\w+)\.lora_([AB])\.weight$")
for name, t in header.items():           # ...layers.0.self_attn.q_proj.
    m = PEFT.search(name)                # lora_A.weight
    if name == "__metadata__":
        continue
    if not m or t["dtype"] != "F32":
        raise ValueError(f"unsupported adapter tensor {name}")
    begin, end = t["data_offsets"]
    layer, matrix, which = m[1], GGUF[m[2]], m[3].lower()
    rows, cols = t["shape"]
    raw = data[begin:end]
    if (rows if which == "a" else cols) != rank or len(raw) != rows * cols * 4:
        raise ValueError(f"bad dimensions for {name}")
    if which == "b" and m[2] in heads:
        count = heads[m[2]]
        if hd % 2 or rows != count * hd:
            raise ValueError(f"check MODEL_DIR for {name}")
        raw = permute(raw, count, rank)
    tensors.append((f"blk.{layer}.{matrix}.weight.lora_{which}",
                    [cols, rows], raw))

kv = [text("general.architecture", "llama"),
      text("general.type", "adapter"), text("adapter.type", "lora"),
      gstr("adapter.lora.alpha")
      + struct.pack("<If", 6, config["lora_alpha"])]
infos, offset = [], 0
for name, dims, raw in tensors:
    infos.append(gstr(name) + struct.pack(f"<I{len(dims)}QIQ", len(dims),
                                          *dims, 0, offset))
    offset += len(raw) + -len(raw) % ALIGN
head = (b"GGUF" + struct.pack("<IQQ", 3, len(tensors), len(kv))
        + b"".join(kv) + b"".join(infos))
with open(sys.argv[2], "wb") as f:
    f.write(head + b"\0" * (-len(head) % ALIGN))
    for name, dims, raw in tensors:
        f.write(raw + b"\0" * (-len(raw) % ALIGN))
print(f"{len(tensors)} tensors, rank {config['r']}, "
      f"alpha {config['lora_alpha']}: {sys.argv[2]}")
