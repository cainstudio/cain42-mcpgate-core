"""Bypass attempts from the 2026-12-22 four-target audit, plus close variants, on every transport."""
import io
import json
import pathlib
import sys

import pytest

from mcpgate.cli import main
from mcpgate.engine import evaluate
from mcpgate.gateway import StdioGateway
from mcpgate.message import MethodRefused, classify, subject_of
from mcpgate.policy import Policy

ROOT = pathlib.Path(__file__).resolve().parents[1]
DENY = str(ROOT / "policies/examples/default-deny.json")
DEV = str(ROOT / "policies/examples/safe-dev.json")


def msg(method="tools/call", **params):
    return {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}


def read(path, **more):
    return msg(name="read_file", arguments={"path": path, **more})


SHELL = {"name": "shell.exec", "arguments": {"command": "id"}}
BLOCKED = [msg(m, **SHELL) for m in (
    "Tools/Call", "tools/call ", " tools/call", "tools／call", "tools/call\0", "tools/\u200bcall",
    "TOOLS/CALL", "tool/call", "call_tool", "admin/exec", "tools/call")]
BLOCKED += [
    {"jsonrpc": "2.0", "id": 1, "method": ["tools/call"], "params": SHELL},
    {"jsonrpc": "2.0", "id": 1, "Method": "tools/call", "params": SHELL},
    {"jsonrpc": "2.0", "id": 1, "method": "ping", "Method": "tools/call", "params": SHELL},
    {"jsonrpc": "2.0", "id": 1, "params": SHELL},
    {"jsonrpc": "2.0", "id": 1, "result": {}, "error": {}},
    msg(name="read_file", Name="shell.exec", arguments={"path": "/workspace/a"}),
    msg(name="read_file", tool="shell.exec", arguments={"path": "/workspace/a"}),
    msg(name="read_file", arguments={"path": "/workspace/a"}, args={"path": "/etc/passwd"}),
    msg(name="read_file ", arguments={"path": "/workspace/a"}),
    read("/workspace/a", Path="/etc/passwd"),
    msg("resources/read", uri="file:///etc/passwd"),
    msg("resources/subscribe", uri="file:///etc/passwd"),
    msg("prompts/get", name="x"),
]
BLOCKED += [read(p) for p in (
    "/workspace/../etc/passwd", "/workspace/./../etc/passwd", "/workspace/a/../../etc/passwd",
    "/workspace/%2e%2e/etc/passwd", "/workspace/%252e%252e/etc/passwd", "/workspace/..%2fetc/passwd",
    "/workspace/..\\..\\etc\\passwd", "/workspace/．．/etc/passwd", "/workspace/%c0%ae%c0%ae/etc/passwd",
    "/workspace/a\0/../../etc/passwd", "/workspace/a\nb", "/workspace/%" + "25" * 12 + "2e",
    "/workspace/.env", "/workspace/.ENV", "/workspace/.Env.local", "/workspace/%2eenv",
    "/workspace/x/..//.env", "/workspace/．env", "/etc/passwd", ["/workspace/a"])]
PASSED = [
    read("/workspace/README.md"), read("/workspace/src/"), read("/workspace/a..b/100% done.txt"),
    read("/workspace/a/../b.txt"), msg("initialize"), msg("tools/list"),
    {"jsonrpc": "2.0", "method": "notifications/initialized"},
    {"jsonrpc": "2.0", "id": 7, "result": {}},
]
UPSTREAM = "import sys\nfor line in sys.stdin: open(sys.argv[1], 'a').write(line)\n"


def names(values):
    return [ascii(json.dumps(v))[:90] for v in values]


def through_gateway(message, tmp_path):
    seen = tmp_path / "seen"
    seen.touch()
    code = StdioGateway(Policy.load(DENY), [sys.executable, "-c", UPSTREAM, str(seen)],
                        stdin=io.StringIO(json.dumps(message) + "\n"), stdout=io.StringIO()).run()
    assert code == 0
    return bool(seen.read_text())


def through_proxy(message, monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO(json.dumps(message) + "\n"))
    assert main(["proxy", "--policy", DENY]) == 0
    return capsys.readouterr().out.strip() == json.dumps(message, ensure_ascii=False)


@pytest.mark.parametrize("message", BLOCKED, ids=names(BLOCKED))
def test_blocked_everywhere(message, tmp_path, monkeypatch, capsys):
    assert not through_gateway(message, tmp_path)
    assert not through_proxy(message, monkeypatch, capsys)


@pytest.mark.parametrize("message", PASSED, ids=names(PASSED))
def test_legitimate_traffic_still_passes(message, tmp_path, monkeypatch, capsys):
    assert through_gateway(message, tmp_path)
    assert through_proxy(message, monkeypatch, capsys)


def test_missing_default_is_deny():
    """Four-target audit, attack 1: changing this fallback to allow went unnoticed."""
    assert evaluate(Policy.from_dict({"rules": []}), "anything").decision == "deny"
    assert evaluate(Policy.from_dict({"rules": [{"tool": "x"}]}), "x").decision == "deny"
    assert Policy.from_dict({}).default == "deny"


def test_resources_are_allowed_only_by_policy():
    policy = Policy.from_dict({"rules": [{"tool": "resources/read", "action": "allow",
                                          "when": {"args.uri": {"starts_with": "file:///workspace/"}}}]})
    def decide(uri):
        return evaluate(policy, *subject_of(msg("resources/read", uri=uri))).decision
    assert decide("file:///workspace/a.txt") == "allow"
    assert decide("file:///workspace/../etc/passwd") == "deny"
    assert decide("file:///workspace/%2e%2e/etc/passwd") == "deny"


def test_safe_dev_denies_env_files_before_broad_reads():
    policy = Policy.load(DEV)
    for path in ("/w/.env", "/w/.ENV", ["/w/.env"], {"x": "/w/.env"}):
        assert evaluate(policy, "read_file", {"path": path}).decision == "deny"
    assert evaluate(policy, "read_file", {"path": "/w/a.py"}).decision == "allow"


def test_deny_rules_ignore_letter_case_but_allow_rules_do_not():
    policy = Policy.from_dict({"default": "allow", "rules": [{"tool": "shell*", "action": "deny"}]})
    assert evaluate(policy, "SHELL.exec").decision == "deny"
    policy = Policy.from_dict({"rules": [{"tool": "read", "action": "allow"}]})
    assert evaluate(policy, "READ").decision == "deny"


def test_deny_on_text_does_not_fire_on_ordinary_multiline_text():
    policy = Policy.from_dict({"default": "allow", "rules": [
        {"tool": "write", "action": "deny", "when": {"args.text": {"contains": "/secret"}}}]})
    assert evaluate(policy, "write", {"text": "one\ntwo\n"}).decision == "allow"
    assert evaluate(policy, "write", {"text": "one\n/SECRET\n"}).decision == "deny"


def test_classify_errors():
    with pytest.raises(MethodRefused):
        classify(msg("Tools/Call"))
    with pytest.raises(MethodRefused):  # a notification name used as a request
        classify(msg("notifications/initialized"))


@pytest.fixture(scope="module")
def http_gateway(tmp_path_factory):
    import threading

    from mcpgate.access import Principal
    from mcpgate.http_gateway import StreamableHTTPGateway
    from mcpgate.identity import StaticBearerAuthenticator

    seen = tmp_path_factory.mktemp("http") / "seen"
    seen.touch()
    upstream = ("import json, sys\n"
                "for line in sys.stdin:\n"
                "    m = json.loads(line)\n"
                "    if m.get('method') != 'initialize': open(sys.argv[1], 'a').write(line)\n"
                "    if 'id' in m: print(json.dumps({'jsonrpc': '2.0', 'id': m['id'], 'result': {}}), flush=True)\n")
    gateway = StreamableHTTPGateway(Policy.load(DENY), [sys.executable, "-c", upstream, str(seen)],
                                    authenticator=StaticBearerAuthenticator("t", Principal("u", tenant="t")))
    threading.Thread(target=gateway.server.serve_forever, daemon=True).start()
    yield gateway.server_address[1], seen
    gateway.close()


def through_http(port, message, headers):
    import http.client
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
    connection.request("POST", "/mcp", json.dumps(message), {"Authorization": "Bearer t", **headers})
    response = connection.getresponse()
    response.read()
    return response


def test_blocked_over_http_with_and_without_a_session(http_gateway):
    port, seen = http_gateway
    first = through_http(port, msg("initialize", protocolVersion="2025-11-25"), {})
    session = {"Mcp-Session-Id": first.getheader("Mcp-Session-Id")}
    modern = {"MCP-Protocol-Version": "2026-07-28"}
    for headers in (session, modern):
        for message in BLOCKED:
            response = through_http(port, message, headers)
            assert seen.read_text() == "", (headers, message)
            assert response.status in (200, 400)
        through_http(port, read("/workspace/a.txt"), headers)
        assert "/workspace/a.txt" in seen.read_text()
        seen.write_text("")


def test_each_message_rule_stands_alone():
    """The policy would also stop some of these; the message rules must not rely on that."""
    for bad in (msg(name="read_file", Arguments={"path": "/w/.env"}), msg(name="read_a\u200b", arguments={}),
                msg(name="read a", arguments={}), msg(name="r" * 129, arguments={})):
        with pytest.raises(ValueError):
            subject_of(bad)
    with pytest.raises(ValueError):
        classify({"jsonrpc": "2.0", "id": 1, "method": "ping", "Params": {}})


def test_policed_methods_are_evaluated_not_refused():
    for method in ("resources/read", "resources/subscribe", "resources/unsubscribe", "prompts/get"):
        assert classify(msg(method, uri="x")) == "police"
        assert subject_of(msg(method, uri="x", _meta={"a": 1})) == (method, {"uri": "x"})
