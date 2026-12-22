import json

OPEN, CLOSE = "<tool_call>", "</tool_call>"

def end_tag(buf):
    # A literal end tag inside a JSON string belongs to the argument.
    quoted = escaped = False
    for i, c in enumerate(buf):
        if escaped:
            escaped = False
        elif quoted and c == "\\":
            escaped = True
        elif c == '"':
            quoted = not quoted
        elif not quoted and buf.startswith(CLOSE, i):
            return i
    return -1

def valid(call):
    return (isinstance(call, dict)
            and isinstance(call.get("name"), str) and bool(call["name"])
            and isinstance(call.get("arguments"), dict))

class ToolCallParser:
    # feed() takes raw decoded model text, in arbitrary pieces.
    def __init__(self):
        self.buf, self.inside = "", False

    def feed(self, delta):
        self.buf += delta
        text, calls = "", []
        while True:
            tag = CLOSE if self.inside else OPEN
            i = end_tag(self.buf) if self.inside else self.buf.find(tag)
            if i < 0:
                break
            if self.inside:
                body = self.buf[:i].strip()
                try:
                    call = json.loads(body)
                except (ValueError, RecursionError):
                    call = None
                if valid(call):
                    calls.append(call)
                else:
                    text += OPEN + self.buf[:i] + CLOSE   # back as text
            else:
                text += self.buf[:i]
            self.buf = self.buf[i + len(tag):]
            self.inside = not self.inside
        if not self.inside:                  # keep a possible partial tag
            keep = max((k for k in range(len(OPEN))
                        if self.buf.endswith(OPEN[:k])), default=0)
            text += self.buf[:len(self.buf) - keep]
            self.buf = self.buf[len(self.buf) - keep:]
        return text, calls

    def close(self):
        # end of the stream: an unfinished call or tag goes back as text
        rest = (OPEN if self.inside else "") + self.buf
        self.buf, self.inside = "", False
        return rest, []
