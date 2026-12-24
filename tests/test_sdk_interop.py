from __future__ import annotations

import json
import os
import pathlib
import sys
import threading

import pytest

from mcpgate.access import Principal
from mcpgate.approval import SQLiteApprovalStore
from mcpgate.http_gateway import StreamableHTTPGateway
from mcpgate.identity import StaticBearerAuthenticator
from mcpgate.policy import Policy
from approvers import KEYS, signed

ROOT = pathlib.Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "tests" / "fixtures" / "official_sdk_server.py"

mcp = pytest.importorskip("mcp")
import anyio
import httpx2
from mcp import Client, StdioServerParameters
from mcp.client.streamable_http import streamable_http_client
from mcp.shared.exceptions import MCPError


def _policy() -> Policy:
    return Policy.from_dict({
        "name": "official-sdk-interop",
        "version": "sdk-test-v1",
        "default": "deny",
        "rules": [{"id": "allow-add", "tool": "add", "action": "allow"}],
    })


async def _exercise_client(client: Client) -> None:
    tools = await client.list_tools()
    assert {tool.name for tool in tools.tools} == {"add", "forbidden"}
    result = await client.call_tool("add", {"a": 2, "b": 3})
    assert result.is_error is False
    assert result.structured_content == {"result": 5}
    try:
        await client.call_tool("forbidden", {"secret": "do-not-run"})
    except MCPError as exc:
        assert "MCPGate deny" in str(exc)
    else:
        raise AssertionError("denied tool call unexpectedly succeeded")


def test_official_sdk_http_client_uses_gateway_and_real_upstream(tmp_path):
    log = tmp_path / "calls.jsonl"
    os.environ["MCPGATE_FIXTURE_LOG"] = str(log)
    gateway = StreamableHTTPGateway(
        _policy(),
        [sys.executable, str(FIXTURE)],
        authenticator=StaticBearerAuthenticator("sdk-secret", Principal("sdk-user", tenant="acme")),
        receipts_path=str(tmp_path / "receipts.jsonl"),
    )
    thread = threading.Thread(target=gateway.serve_forever, daemon=True)
    thread.start()
    try:
        async def run() -> None:
            async with httpx2.AsyncClient(
                headers={"Authorization": "Bearer sdk-secret"},
                timeout=httpx2.Timeout(30.0, read=30.0),
            ) as http_client:
                transport = streamable_http_client(
                    f"http://127.0.0.1:{gateway.server_address[1]}/mcp",
                    http_client=http_client,
                )
                async with Client(transport) as client:
                    assert client.protocol_version == "2026-07-28"
                    assert client.server_info.name == "MCPGate official SDK fixture"
                    await _exercise_client(client)

        anyio.run(run)
    finally:
        gateway.close()
        thread.join(timeout=3)
        os.environ.pop("MCPGATE_FIXTURE_LOG", None)

    calls = [json.loads(line) for line in log.read_text().splitlines()]
    assert calls == [{"tool": "add", "arguments": {"a": 2, "b": 3}}]


def test_official_sdk_stdio_client_uses_gateway_and_real_upstream(tmp_path):
    log = tmp_path / "calls.jsonl"
    policy_path = tmp_path / "policy.json"
    policy_path.write_text(json.dumps(_policy().to_dict()), encoding="utf-8")
    env = {"PYTHONPATH": str(ROOT / "src"), "MCPGATE_FIXTURE_LOG": str(log)}
    server = StdioServerParameters(
        command=sys.executable,
        args=[
            "-m",
            "mcpgate",
            "gateway",
            "--policy",
            str(policy_path),
            "--",
            sys.executable,
            str(FIXTURE),
        ],
        env=env,
    )

    async def run() -> None:
        async with Client(server) as client:
            assert client.protocol_version == "2026-07-28"
            await _exercise_client(client)

    anyio.run(run)
    calls = [json.loads(line) for line in log.read_text().splitlines()]
    assert calls == [{"tool": "add", "arguments": {"a": 2, "b": 3}}]


def test_official_sdk_http_clients_are_isolated(tmp_path):
    log = tmp_path / "calls.jsonl"
    os.environ["MCPGATE_FIXTURE_LOG"] = str(log)
    gateway = StreamableHTTPGateway(
        _policy(),
        [sys.executable, str(FIXTURE)],
        authenticator=StaticBearerAuthenticator("sdk-secret", Principal("sdk-user", tenant="acme")),
    )
    thread = threading.Thread(target=gateway.serve_forever, daemon=True)
    thread.start()

    async def one_client() -> None:
        async with httpx2.AsyncClient(
            headers={"Authorization": "Bearer sdk-secret"},
            timeout=httpx2.Timeout(30.0, read=30.0),
        ) as http_client:
            transport = streamable_http_client(
                f"http://127.0.0.1:{gateway.server_address[1]}/mcp",
                http_client=http_client,
            )
            async with Client(transport) as client:
                result = await client.call_tool("add", {"a": 4, "b": 6})
                assert result.structured_content == {"result": 10}

    async def run() -> None:
        async with anyio.create_task_group() as task_group:
            task_group.start_soon(one_client)
            task_group.start_soon(one_client)

    try:
        anyio.run(run)
    finally:
        gateway.close()
        thread.join(timeout=3)
        os.environ.pop("MCPGATE_FIXTURE_LOG", None)

    calls = [json.loads(line) for line in log.read_text().splitlines()]
    assert len(calls) == 2
    assert all(call["tool"] == "add" for call in calls)


def test_official_sdk_http_client_requires_and_uses_approval(tmp_path):
    log = tmp_path / "calls.jsonl"
    os.environ["MCPGATE_FIXTURE_LOG"] = str(log)
    policy = Policy.from_dict({
        "name": "official-sdk-approval",
        "version": "sdk-approval-v1",
        "default": "deny",
        "rules": [{"id": "allow-add", "tool": "add", "action": "require_approval"}],
    })
    requester = Principal("sdk-user", tenant="acme")
    approver = Principal("operator", tenant="acme", roles=frozenset({"approver"}))
    store = SQLiteApprovalStore(str(tmp_path / "approvals.db"), approver_keys=KEYS)
    gateway = StreamableHTTPGateway(
        policy,
        [sys.executable, str(FIXTURE)],
        authenticator=StaticBearerAuthenticator("sdk-secret", requester),
        approval_store=store,
        receipts_path=str(tmp_path / "receipts.jsonl"),
    )
    thread = threading.Thread(target=gateway.serve_forever, daemon=True)
    thread.start()
    try:
        async def run() -> None:
            async with httpx2.AsyncClient(
                headers={"Authorization": "Bearer sdk-secret"},
                timeout=httpx2.Timeout(30.0, read=30.0),
            ) as http_client:
                transport = streamable_http_client(
                    f"http://127.0.0.1:{gateway.server_address[1]}/mcp",
                    http_client=http_client,
                )
                async with Client(transport) as client:
                    with pytest.raises(MCPError) as raised:
                        await client.call_tool("add", {"a": 2, "b": 3})
                    assert raised.value.code == -32001
                    approval_id = raised.value.data["approval"]["approval_id"]
                    assert store.get(approval_id).state == "PENDING"
                    gateway.approve_approval(approval_id, approver, signature=signed(store, approval_id, approver))
                    result = await client.call_tool(
                        "add", {"a": 2, "b": 3},
                        meta={"mcpgate": {"approval_id": approval_id}},
                    )
                    assert result.structured_content == {"result": 5}

        anyio.run(run)
    finally:
        gateway.close()
        thread.join(timeout=3)
        store.close()
        os.environ.pop("MCPGATE_FIXTURE_LOG", None)

    calls = [json.loads(line) for line in log.read_text().splitlines()]
    assert calls == [{"tool": "add", "arguments": {"a": 2, "b": 3}}]
