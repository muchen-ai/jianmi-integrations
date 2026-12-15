"""Exercise the real stdio adapter against a synthetic loopback origin."""
import asyncio
import json
import os
import sys
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / "mcp/jianmi-mcp-server"
sys.path.insert(0, str(BRIDGE))
import server

TOKEN = "synthetic-test-only"
UNAVAILABLE = {"status": "unavailable"}


class Enterprise(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        self.server.calls.append((self.path, self.headers.get("Authorization")))
        status, mime, raw = self.server.payload
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Location", "/should-not-follow")
        self.end_headers()
        self.wfile.write(raw)


class BridgeTest(unittest.IsolatedAsyncioTestCase):
    async def test_stdio(self):
        with ThreadingHTTPServer(("127.0.0.1", 0), Enterprise) as api:
            api.calls = []
            threading.Thread(target=api.serve_forever, daemon=True).start()
            try:
                params = StdioServerParameters(
                    command=sys.executable, args=[str(BRIDGE / "server.py")],
                    env={"JIANMI_ORIGIN": f"http://127.0.0.1:{api.server_port}",
                         "JIANMI_TOOL_TOKEN": TOKEN})
                async with stdio_client(params) as (rx, tx), ClientSession(rx, tx) as client:
                    await client.initialize()
                    tools = (await client.list_tools()).tools
                    self.assertEqual([t.name for t in tools], ["list_my_tasks"])
                    self.assertTrue(tools[0].annotations.readOnlyHint)
                    self.assertEqual(tools[0].outputSchema, server.TOOL.outputSchema)
                    for name, args in (("list_my_tasks", {"member": "other"}), ("approve", {})):
                        denied = await client.call_tool(name, args)
                        self.assertTrue(denied.isError)
                    self.assertEqual(api.calls, [])

                    cases = json.loads((ROOT / "examples/list_my_tasks.json").read_text())
                    fixtures = [
                        (200, "application/json", json.dumps(c["output"]).encode(),
                         c["output"] if c["valid"] else UNAVAILABLE)
                        for c in cases if "output" in c
                    ]
                    ok = b'{"status":"ok","pendingReview":2,"pendingResubmission":0}'
                    fixtures += [
                        (200, "application/json", ok.replace(b":2", b":2.0"), UNAVAILABLE),
                        (200, "application/json", ok.replace(b":2", b':2,"pendingReview":1'), UNAVAILABLE),
                        (200, "text/plain", ok, UNAVAILABLE),
                        (200, "application/json", ok + b" " * 1025, UNAVAILABLE),
                        (200, "application/json", b"{", UNAVAILABLE),
                        (302, "application/json", ok, UNAVAILABLE),
                        (403, "application/json", ok, UNAVAILABLE),
                        (500, "application/json", b"sensitive error", UNAVAILABLE),
                    ]
                    for status, mime, raw, expected in fixtures:
                        api.payload = status, mime, raw
                        result = await client.call_tool("list_my_tasks", {})
                        self.assertFalse(result.isError)
                        self.assertEqual(result.structuredContent, expected)
                        self.assertEqual(json.loads(result.content[0].text), expected)
                    self.assertEqual(api.calls, [
                        ("/api/v1/me/task-counts", f"Bearer {TOKEN}")] * len(fixtures))
            finally:
                await asyncio.to_thread(api.shutdown)

    async def test_disallowed_configuration(self):
        with patch.object(server.http.client, "HTTPSConnection") as https, \
                patch.object(server.http.client, "HTTPConnection") as http:
            for url, token in (("https://example.invalid", ""), ("http://example.invalid", TOKEN),
                               ("https://user@example.invalid", TOKEN), ("https://example.invalid/a", TOKEN)):
                with patch.dict(os.environ, JIANMI_ORIGIN=url, JIANMI_TOOL_TOKEN=token):
                    self.assertEqual(await server.call_tool("list_my_tasks", {}), UNAVAILABLE)
            https.assert_not_called()
            http.assert_not_called()

    async def test_timeout(self):
        with patch.object(server, "read_counts", side_effect=TimeoutError):
            self.assertEqual(await server.call_tool("list_my_tasks", {}), UNAVAILABLE)


if __name__ == "__main__":
    unittest.main()
