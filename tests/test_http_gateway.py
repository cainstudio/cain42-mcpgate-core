import http.client
import json
import os
import pathlib
import sys
import threading

import pytest

from mcpgate.access import Principal
from mcpgate.http_gateway import StreamableHTTPGateway
from mcpgate.identity import StaticBearerAuthenticator
from mcpgate.policy import Policy

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_streamable_http_rejects_non_loopback_bind():
    with pytest.raises(ValueError, match="insecure remote HTTP bind refused"):
        StreamableHTTPGateway(
            Policy.from_dict({"name": "http-test", "default": "deny", "rules": []}),
            [],
            host="0.0.0.0",
        )


def _request(port, method, payload=None, *, token=None, session=None):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    body = json.dumps(payload) if payload is not None else None
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if session:
        headers["Mcp-Session-Id"] = session
    connection.request(method, "/mcp", body=body, headers=headers)
    response = connection.getresponse()
    data = response.read()
    return response.status, response.getheaders(), json.loads(data) if data else None


def test_streamable_http_initializes_routes_and_blocks_denied_calls(tmp_path):
    policy = Policy.from_dict({
        "name": "http-test",
        "default": "deny",
        "rules": [{"id": "read", "tool": "read_file", "action": "allow"}],
    })
    seen = tmp_path / "seen.jsonl"
    receipts = tmp_path / "receipts.jsonl"
    server = tmp_path / "server.py"
    server.write_text(
        "import json, sys\n"
        f"seen = open({str(seen)!r}, 'a', encoding='utf-8')\n"
        "for line in sys.stdin:\n"
        "    msg = json.loads(line)\n"
        "    method = msg.get('method')\n"
        "    if method == 'tools/call':\n"
        "        seen.write(json.dumps(msg) + '\\n'); seen.flush()\n"
        "    if 'id' not in msg:\n"
        "        continue\n"
        "    if method == 'initialize':\n"
        "        result = {'protocolVersion': msg['params']['protocolVersion'], 'capabilities': {'tools': {}}, 'serverInfo': {'name': 'fixture', 'version': '1'}}\n"
        "    elif method == 'tools/list':\n"
        "        result = {'tools': [{'name': 'read_file'}, {'name': 'shell'}]}\n"
        "    else:\n"
        "        result = {'content': [{'type': 'text', 'text': 'upstream result'}]}\n"
        "    print(json.dumps({'jsonrpc': '2.0', 'id': msg['id'], 'result': result}), flush=True)\n"
    )
    gateway = StreamableHTTPGateway(
        policy,
        [sys.executable, str(server)],
        authenticator=StaticBearerAuthenticator("secret", Principal("agent", tenant="acme")),
        receipts_path=str(receipts),
    )
    thread = threading.Thread(target=gateway.serve_forever, daemon=True)
    thread.start()
    port = gateway.server_address[1]
    try:
        status, _, body = _request(
            port, "POST",
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}},
        )
        assert status == 401
        assert body["error"]["code"] == -32000

        status, headers, body = _request(
            port, "POST",
            {"jsonrpc": "2.0", "id": 1, "method": "initialize",
             "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "1"}}},
            token="secret",
        )
        assert status == 200
        session = dict(headers)["Mcp-Session-Id"]
        assert body["result"]["serverInfo"]["name"] == "fixture"

        status, _, body = _request(
            port, "POST",
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
            token="secret", session=session,
        )
        assert status == 200
        assert [tool["name"] for tool in body["result"]["tools"]] == ["read_file", "shell"]

        status, _, body = _request(
            port, "POST",
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
             "params": {"name": "read_file", "arguments": {"path": "a"}}},
            token="secret", session=session,
        )
        assert status == 200
        assert body["result"]["content"][0]["text"] == "upstream result"

        status, _, body = _request(
            port, "POST",
            {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
             "params": {"name": "shell", "arguments": {"command": "id"}}},
            token="secret", session=session,
        )
        assert status == 200
        assert body["error"]["code"] == -32001

        status, _, _ = _request(
            port, "DELETE", token="secret", session=session,
        )
        assert status == 204
    finally:
        gateway.close()
        thread.join(timeout=3)

    calls = [json.loads(line) for line in seen.read_text().splitlines()]
    assert [call["params"]["name"] for call in calls] == ["read_file"]
    decisions = [json.loads(line)["decision"]["decision"] for line in receipts.read_text().splitlines()]
    assert decisions == ["allow", "deny"]
    allowed = json.loads(receipts.read_text().splitlines()[0])
    assert allowed["request"]["actor"] == "agent"
    assert allowed["request"]["context"]["tenant"] == "acme"
