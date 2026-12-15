"""Single-member, read-only MCP bridge. All authorization lives in the enterprise API."""
import asyncio
import http.client
import ipaddress
import json
import os
from pathlib import Path
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator
from mcp import types
from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server

CONTRACT = Path(__file__).resolve().parents[2] / "contracts/list_my_tasks.json"
TOOL = types.Tool(
    **json.loads(CONTRACT.read_text(encoding="utf-8")),
    annotations=types.ToolAnnotations(readOnlyHint=True, openWorldHint=False),
)
INPUT = Draft202012Validator(TOOL.inputSchema)
OUTPUT = Draft202012Validator(TOOL.outputSchema)
SERVER = Server("jianmi-my-tasks", version="1.0.0")
MAX_BODY = 1024


def unique_fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate field")
    return result


def reject_noninteger(_):
    raise ValueError("expected an integer")


def read_counts():
    origin = urlsplit(os.environ.get("JIANMI_ORIGIN", ""))
    token = os.environ.get("JIANMI_TOOL_TOKEN", "")
    if (not origin.hostname or origin.username is not None or origin.path not in ("", "/")
            or origin.query or origin.fragment or not token or not token.isprintable()):
        raise ValueError("invalid configuration")
    if origin.scheme == "https":
        client = http.client.HTTPSConnection(origin.hostname, origin.port, timeout=5)
    elif origin.scheme == "http" and ipaddress.ip_address(origin.hostname).is_loopback:
        client = http.client.HTTPConnection(origin.hostname, origin.port, timeout=5)
    else:
        raise ValueError("HTTPS required")
    try:
        client.request("GET", "/api/v1/me/task-counts", headers={
            "Accept": "application/json", "Authorization": f"Bearer {token}",
        })
        response = client.getresponse()
        if response.status != 200 or response.headers.get_content_type() != "application/json":
            raise ValueError("invalid response")
        raw = response.read(MAX_BODY + 1)
        if len(raw) > MAX_BODY:
            raise ValueError("response too large")
        data = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_fields,
                          parse_float=reject_noninteger, parse_constant=reject_noninteger)
        if not OUTPUT.is_valid(data):
            raise ValueError("contract mismatch")
        return data
    finally:
        client.close()


@SERVER.list_tools()
async def list_tools():
    return [TOOL]


@SERVER.call_tool(validate_input=False)
async def call_tool(name, arguments):
    # Avoid reflecting unexpected keys or remote error messages into the conversation.
    if name != TOOL.name or not INPUT.is_valid(arguments):
        raise ValueError("仅支持 list_my_tasks 和空对象参数")
    try:
        return await asyncio.wait_for(asyncio.to_thread(read_counts), timeout=6)
    except (OSError, http.client.HTTPException, ValueError, RecursionError):
        return {"status": "unavailable"}


async def main():
    async with stdio_server() as (reader, writer):
        await SERVER.run(reader, writer, SERVER.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(main())
