"""Trace both paths of the printed loop without running a command or server."""
import contextlib
import io
import json
import runpy
from unittest.mock import patch


def exercise(allow):
    proposal = {"role": "assistant", "content": None, "tool_calls": [{
        "id": "call_0", "type": "function",
        "function": {"name": "bash", "arguments": '{"command":"ls src/*.py"}'}
    }]}
    replies = iter([proposal, {"role": "assistant", "content": "finished"}])
    turns = []

    def reply(request):
        turns.append(json.loads(request.data)["messages"])
        body = {"choices": [{"message": next(replies)}]}
        return io.BytesIO(json.dumps(body).encode())

    with patch("urllib.request.urlopen", reply), patch("subprocess.run") as run, \
         patch("builtins.input", side_effect=["List the Python files in src/", allow]), \
         contextlib.redirect_stdout(io.StringIO()):
        run.return_value.stdout = "src/demo.py"
        run.return_value.stderr = ""
        runpy.run_path("agent_loop.py")
    assert run.call_count == int(allow == "y")
    expected = "src/demo.py" if allow == "y" else "the user declined to run this command"
    assert turns[1] == turns[0] + [proposal, {
        "role": "tool", "tool_call_id": "call_0", "content": expected}]


exercise("n")
exercise("y")
