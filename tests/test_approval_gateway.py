import http.client
import io
import json
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta

import pytest

from mcpgate.access import Principal
from mcpgate.approval import SQLiteApprovalStore
from mcpgate.http_gateway import StreamableHTTPGateway
from mcpgate.gateway import StdioGateway
from mcpgate.identity import StaticBearerAuthenticator
from mcpgate.policy import Policy
from approvers import KEYS, approve, signed


def _request(port, payload, *, token="secret", session=None, protocol=None):
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Authorization": f"Bearer {token}",
    }
    if session:
        headers["Mcp-Session-Id"] = session
    if protocol:
        headers["MCP-Protocol-Version"] = protocol
    connection.request("POST", "/mcp", json.dumps(payload), headers)
    response = connection.getresponse()
    data = response.read()
    return response.status, dict(response.getheaders()), json.loads(data) if data else None


def _gateway(tmp_path, *, policy, store, seen, approval_ttl=timedelta(minutes=10)):
    server = tmp_path / "upstream.py"
    server.write_text(
        "import json, sys\n"
        f"seen = open({str(seen)!r}, 'a', encoding='utf-8')\n"
        "for line in sys.stdin:\n"
        "    msg = json.loads(line)\n"
        "    if msg.get('method') == 'tools/call':\n"
        "        seen.write(json.dumps(msg) + '\\n'); seen.flush()\n"
        "    if 'id' in msg:\n"
        "        print(json.dumps({'jsonrpc': '2.0', 'id': msg['id'], 'result': {'ok': True}}), flush=True)\n"
    )
    principal = Principal("requester", tenant="acme")
    gateway = StreamableHTTPGateway(
        policy,
        [sys.executable, str(server)],
        authenticator=StaticBearerAuthenticator("secret", principal),
        approval_store=store,
        approval_ttl=approval_ttl,
        receipts_path=str(tmp_path / "receipts.jsonl"),
    )
    thread = threading.Thread(target=gateway.serve_forever, daemon=True)
    thread.start()
    return gateway, thread, principal


def _initialize(port):
    status, headers, body = _request(
        port,
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "initialize",
            "params": {
                "protocolVersion": "2025-06-18",
                "capabilities": {},
                "clientInfo": {"name": "approval-test", "version": "1"},
            },
        },
    )
    assert status == 200
    return headers["Mcp-Session-Id"], body


def test_http_pending_approval_is_non_executable_until_approved(tmp_path):
    policy = Policy.from_dict({
        "name": "approval",
        "version": "policy-v1",
        "default": "deny",
        "rules": [{"id": "deploy", "tool": "deploy", "action": "require_approval"}],
    })
    store = SQLiteApprovalStore(str(tmp_path / "approvals.db"), approver_keys=KEYS)
    seen = tmp_path / "seen.jsonl"
    gateway, thread, requester = _gateway(tmp_path, policy=policy, store=store, seen=seen)
    approver = Principal("operator", tenant="acme", roles=frozenset({"approver"}))
    try:
        session, _ = _initialize(gateway.server_address[1])
        call = {
            "jsonrpc": "2.0", "id": 2, "method": "tools/call",
            "params": {"name": "deploy", "arguments": {"env": "prod"}},
        }
        status, _, body = _request(gateway.server_address[1], call, session=session)
        assert status == 200
        approval_id = body["error"]["data"]["approval"]["approval_id"]
        assert store.get(approval_id).state == "PENDING"
        assert not seen.exists() or seen.read_text() == ""

        gateway.approve_approval(approval_id, approver, signature=signed(store, approval_id, approver))
        approved_call = {
            **call,
            "id": 3,
            "params": {
                **call["params"],
                "_meta": {"mcpgate": {"approval_id": approval_id}},
            },
        }
        status, _, body = _request(
            gateway.server_address[1], approved_call, session=session
        )
        assert status == 200
        assert body["result"]["ok"] is True
        assert store.get(approval_id).state == "EXECUTED"

        status, _, replay = _request(
            gateway.server_address[1], approved_call, session=session
        )
        assert replay["error"]["code"] == -32001
        assert len(seen.read_text().splitlines()) == 1
    finally:
        gateway.close()
        thread.join(timeout=3)
        store.close()
    receipts = [
        json.loads(line)
        for line in (tmp_path / "receipts.jsonl").read_text().splitlines()
    ]
    states = {
        item["approval"]["state"]
        for item in receipts
        if "approval" in item and isinstance(item["approval"], dict)
    }
    assert {"PENDING", "APPROVED", "EXECUTING", "EXECUTED"} <= states


def test_approval_binding_expiry_revocation_and_concurrent_claim(tmp_path):
    requester = Principal("requester", tenant="acme")
    approver = Principal("operator", tenant="acme", roles=frozenset({"approver"}))
    other_tenant = Principal("other", tenant="other", roles=frozenset({"approver"}))
    store = SQLiteApprovalStore(str(tmp_path / "approvals.db"), approver_keys=KEYS)

    expired = store.create(
        requester, "deploy", {"env": "prod"}, required_role="approver",
        ttl=timedelta(microseconds=1),
    )
    import time
    time.sleep(0.01)
    with pytest.raises(PermissionError, match="expired"):
        approve(store, expired.approval_id, approver)
    assert store.get(expired.approval_id).state == "EXPIRED"

    revoked = store.create(requester, "deploy", {"env": "prod"}, required_role="approver")
    store.revoke(revoked.approval_id)
    with pytest.raises(PermissionError):
        approve(store, revoked.approval_id, approver)

    denied = store.create(requester, "deploy", {"env": "prod"}, required_role="approver")
    store.deny(denied.approval_id, approver)
    assert store.get(denied.approval_id).state == "DENIED"
    with pytest.raises(PermissionError):
        store.claim(denied.approval_id, requester, "deploy", {"env": "prod"})

    bound = store.create(requester, "deploy", {"env": "prod"}, required_role="approver")
    with pytest.raises(PermissionError):
        approve(store, bound.approval_id, other_tenant)
    approve(store, bound.approval_id, approver)
    with pytest.raises(PermissionError):
        store.claim(bound.approval_id, requester, "deploy", {"env": "staging"})

    results = []
    with ThreadPoolExecutor(max_workers=2) as pool:
        futures = [
            pool.submit(store.claim, bound.approval_id, requester, "deploy", {"env": "prod"})
            for _ in range(2)
        ]
        for future in futures:
            try:
                results.append(future.result())
            except PermissionError:
                pass
    assert len(results) == 1
    store.complete(bound.approval_id, success=False)
    assert store.get(bound.approval_id).state == "FAILED"
    with pytest.raises(PermissionError):
        store.claim(bound.approval_id, requester, "deploy", {"env": "prod"})
    store.close()


def test_stdio_uses_the_same_approval_boundary(tmp_path):
    policy = Policy.from_dict({
        "name": "stdio-approval",
        "version": "stdio-v1",
        "default": "deny",
        "rules": [{"id": "deploy", "tool": "deploy", "action": "require_approval"}],
    })
    requester = Principal("stdio-client", kind="local", tenant="local")
    approver = Principal("operator", tenant="local", roles=frozenset({"approver"}))
    store = SQLiteApprovalStore(str(tmp_path / "approvals.db"), approver_keys=KEYS)
    context = {
        "method": "tools/call",
        "tenant": "local",
        "identity_kind": "local",
        "policy_name": "stdio-approval",
        "policy_version": "stdio-v1",
        "rule_id": "deploy",
    }
    approval = store.create(
        requester, "deploy", {"env": "prod"}, required_role="approver",
        policy_context=context,
    )
    approve(store, approval.approval_id, approver)
    seen = tmp_path / "seen.jsonl"
    server = tmp_path / "upstream.py"
    server.write_text(
        "import json, sys\n"
        f"seen = open({str(seen)!r}, 'a', encoding='utf-8')\n"
        "for line in sys.stdin:\n"
        "    msg = json.loads(line)\n"
        "    if msg.get('method') == 'tools/call': seen.write(line); seen.flush()\n"
        "    if 'id' in msg: print(json.dumps({'jsonrpc':'2.0','id':msg['id'],'result':{'ok':True}}), flush=True)\n"
    )
    incoming = io.StringIO("\n".join([
        json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
        json.dumps({
            "jsonrpc": "2.0", "id": 2, "method": "tools/call",
            "params": {
                "name": "deploy", "arguments": {"env": "prod"},
                "_meta": {"mcpgate": {"approval_id": approval.approval_id}},
            },
        }),
        "",
    ]))
    output = io.StringIO()
    gateway = StdioGateway(
        policy, [sys.executable, str(server)], stdin=incoming, stdout=output,
        approval_store=store, principal=requester,
    )
    assert gateway.run() == 0
    responses = [json.loads(line) for line in output.getvalue().splitlines()]
    assert any(item.get("id") == 2 and item.get("result", {}).get("ok") for item in responses)
    assert len(seen.read_text().splitlines()) == 1
    assert store.get(approval.approval_id).state == "EXECUTED"
    store.close()
