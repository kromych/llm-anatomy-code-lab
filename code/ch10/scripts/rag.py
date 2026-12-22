# rag.py EMBED_BASE CHAT_BASE DOCUMENT QUESTIONS [K ...]
# QUESTIONS contains one question, a tab and a substring to look for
# per line. Report retrieval and reply hits separately for each K.
# Use a trusted document and local models. Standard library only.
import json, sys, urllib.request
from embed import embed, rank

def passages_of(text, limit):
    """Split on blank lines, then at line ends where possible.
    Count body characters including line breaks, excluding the heading.
    Keep the rest of an overlong line for the next passage."""
    if limit < 1:
        raise ValueError("need a positive passage length")
    out, heading, piece = [], "", ""
    for line in text.splitlines(keepends=True):
        title = line.startswith("#")
        if title or not line.strip() or len(piece) + len(line) > limit:
            if piece:
                out.append(heading + "\n" + piece)
                piece = ""
        if title:
            heading = line.lstrip("# ").rstrip()
        elif line.strip():
            for i in range(0, len(line), limit):
                part = line[i:i + limit]
                if i + limit < len(line):
                    out.append(heading + "\n" + part)
                else:
                    piece += part
    if piece:
        out.append(heading + "\n" + piece)
    return out

def vectors_of(base, passages, batch=16):
    return [v for i in range(0, len(passages), batch)
            for v in embed(base, passages[i:i + batch])]

def answer(base, question, found):
    system = "Answer in one short sentence."
    if found:
        system += " Answer from the documentation supplied by the user."
        question = "Documentation:\n" + "\n---\n".join(found) + \
            "\n\nQuestion: " + question
    body = {"model": "chat", "temperature": 0, "max_tokens": 100,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": question}],
            "chat_template_kwargs": {"enable_thinking": False}}
    req = urllib.request.Request(base + "/chat/completions",
                                 json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    reply = json.load(urllib.request.urlopen(req, timeout=300))
    return (reply["choices"][0]["message"]["content"],
            reply["usage"]["prompt_tokens"])

def main():
    embed_base, chat_base = sys.argv[1:3]
    with open(sys.argv[3], encoding="utf-8") as f:
        text = f.read()
    with open(sys.argv[4], encoding="utf-8") as f:
        questions = [line.rstrip("\n").split("\t") for line in f]
    counts = [int(k) for k in sys.argv[5:]] or [3]
    if not questions or min(counts) < 1 or any(not s for q, s in questions):
        raise ValueError("supply questions, nonempty targets and K >= 1")
    print(f"{len(text)} characters, {len(questions)} questions")
    print("body limit  passages  first", *(f"  top {k}" for k in counts))
    for limit in (300, 600, 1200, 2400):
        passages = passages_of(text, limit)
        if not passages:
            raise ValueError("empty document")
        vectors = vectors_of(embed_base, passages)
        rows = []
        for q, target in questions:
            found = [p for _, p in rank(embed_base, q, passages,
                                        vectors, len(passages))]
            pos = next((i for i, p in enumerate(found, 1) if target in p),
                       None)
            rows.append((q, target, pos, found[:max(counts)]))
        def hits(k):
            return sum(pos is not None and pos <= k for q, t, pos, f in rows)
        print(f"{limit:10} {len(passages):9} {hits(1):6}",
              *(f"{hits(k):7}" for k in counts))
        if limit == 600:
            kept = rows

    for k in [0] + counts:
        matches = tokens = 0
        for q, target, pos, found in kept:
            reply, n = answer(chat_base, q, found[:k])
            matches += target in reply
            tokens += n
            print(f"K={k} {target} at rank {pos},",
                  "hit" if target in reply else "miss", "->", repr(reply))
        print(f"K={k:2}  {matches:2} of {len(kept)} substring hits, "
              f"{tokens / len(kept):.0f} prompt tokens per question")

if __name__ == "__main__":
    main()
