"""Exercise the book's stdio subset of MCP with no network or models."""
import json
import queue
import sys
import unittest
from unittest.mock import Mock, patch

import files_server as fs
import mcp_client as mc


class Protocol(unittest.TestCase):
    def test_messages(self):
        def request(rid, args):
            msg = {"jsonrpc": "2.0", "method": "tools/call", "id": rid,
                   "params": {"name": "list_files", "arguments": args,
                              "_meta": {fs.P + "protocolVersion": fs.MODERN[0],
                                        fs.P + "clientCapabilities": {}}}}
            return fs.respond(json.dumps(msg))
        for rid in (None, True, False, 1.5):
            reply = request(rid, {})
            self.assertEqual(reply["error"]["code"], -32600)
            self.assertIsNone(reply["id"])
        self.assertIn("result", request("x", {}))
        self.assertEqual(request(0, [])["error"]["code"], -32602)
        self.assertTrue(request(1, {"extra": 0})["result"]["isError"])
        self.assertTrue(request(1, {"path": 3})["result"]["isError"])

    def test_stdio(self):
        c = mc.Connection([sys.executable, "-B", "files_server.py", "sample"])
        try:
            c.open()
            self.assertFalse(c.legacy)
            result = c.request("tools/call", {"name": "list_files"})
            self.assertIn("todo.txt", result["content"][0]["text"])
        finally:
            c.close()

    def test_probe(self):
        client = mc.Connection.__new__(mc.Connection)
        client.handshake = Mock(return_value="legacy")
        def error(code, supported=()):
            return mc.RpcError({"code": code, "data": {"supported": supported}})
        for code in (-32020, -32021, -32022):
            client.request = Mock(side_effect=error(code, mc.LEGACY))
            self.assertRaises(mc.RpcError, client.open)
        client.request = Mock(return_value={"supportedVersions": []})
        self.assertRaises(RuntimeError, client.open)
        success = {"supportedVersions": mc.MODERN}
        for second in (queue.Empty(), error(-32602), error(-32022, mc.MODERN)):
            client.request = Mock(side_effect=[error(-32022, mc.MODERN), second])
            self.assertRaises(type(second), client.open)
        client.request = Mock(side_effect=[error(-32022, mc.MODERN), success])
        self.assertEqual(client.open(), success)
        self.assertEqual(client.version, mc.MODERN[0])
        client.handshake.assert_not_called()
        for old in (error(-32602), queue.Empty()):
            client.request = Mock(side_effect=old)
            self.assertEqual(client.open(), "legacy")

    def test_notifications_do_not_renew_deadline(self):
        c = mc.Connection.__new__(mc.Connection)
        c.legacy, c.ids, c.send = True, iter([1]), Mock()
        c.inbox = Mock()
        c.inbox.get.side_effect = [{"method": "notice"}, {"id": 1, "result": {}}]
        with patch.object(mc.time, "monotonic", side_effect=[0, 1, 3]):
            self.assertRaises(queue.Empty, c.request, "test", timeout=2)
        c.inbox.get.assert_called_once_with(timeout=1)


if __name__ == "__main__":
    unittest.main()
