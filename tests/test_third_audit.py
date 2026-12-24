"""MG-06, MG-07 and MG-17 of the third Grokbot audit."""
import pytest
from mcpgate.approval import ApprovalStore, SQLiteApprovalStore
from mcpgate.engine import evaluate
from mcpgate.policy import Policy

ALLOW = {"id": "a", "tool": "read_*", "action": "allow"}
ENV = {"id": "d", "tool": "*", "action": "deny", "when": {"args.path": {"contains": ".env"}}}


def decide(rules, tool, args, default="deny"):
    return evaluate(Policy.from_dict({"version": "1", "name": "t", "default": default, "rules": rules}), tool, args).decision


@pytest.mark.parametrize("path", ["/a/.env", "/a/.ENV", "/a/%2eenv", "/a/.e\u200bnv", "/a/\uff0eenv"])
@pytest.mark.parametrize("rules", [[ALLOW, ENV], [ENV, ALLOW]])
def test_deny_wins_in_any_order(rules, path):
    assert decide(rules, "read_file", {"path": path}) == "deny"


def test_approval_beats_allow_and_fallback_deny_does_not_block_everything():
    ask = {"id": "q", "tool": "read_file", "action": "require_approval"}; rest = {"id": "z", "tool": "*", "action": "deny"}
    assert decide([ALLOW, ask], "read_file", {}) == "require_approval"
    assert decide([ALLOW, rest], "read_file", {}) == "allow"
    assert decide([ALLOW, rest], "write_file", {}, default="allow") == "deny"


def test_no_way_to_let_the_gateway_sign(tmp_path):
    from approvers import KEYS
    path = str(tmp_path / "a.db")
    for make in (lambda **k: ApprovalStore(b"k", **k), lambda **k: SQLiteApprovalStore(path, b"k", **k)):
        for bad in ({}, {"approver_keys": {}}, {"approver_keys": None}):
            with pytest.raises(ValueError): make(**bad)
        with pytest.raises(TypeError): make(gateway_signs=True)
        with pytest.raises(TypeError): make(approver_keys=KEYS, gateway_signs=True)
        assert not hasattr(make(approver_keys=KEYS), "_sign")


BAD = ['{"jsonrpc":"2.0","id":1,"method":"tools/call","method":"ping"}', '{"a":{"b":1,"b":2}}', '{"a":NaN}', "[" * 200000]


@pytest.mark.parametrize("text", BAD)
def test_json_with_two_readings_is_refused(text):
    from mcpgate.message import strict_json
    with pytest.raises(ValueError): strict_json(text)


@pytest.mark.parametrize("text", BAD)
def test_stdio_gateway_never_forwards_it(text, tmp_path):
    import io, json, sys
    from mcpgate.gateway import StdioGateway
    got = tmp_path / "got"; code = f"import sys\nfor l in sys.stdin: open({str(got)!r},'a').write(l)"
    out = io.StringIO(); policy = Policy.from_dict({"version": "1", "name": "t", "default": "allow", "rules": []})
    StdioGateway(policy, [sys.executable, "-c", code], stdin=io.StringIO(text + "\n"), stdout=out).run()
    assert not got.exists() and json.loads(out.getvalue().splitlines()[0])["error"]["code"] == -32700


@pytest.mark.parametrize("name,text", [("p.json", '{"version":"1","name":"t","default":"deny","default":"allow","rules":[]}'),
                                       ("p.yaml", "version: '1'\nname: t\ndefault: deny\ndefault: allow\nrules: []\n")])
def test_policy_with_repeated_key_is_refused(name, text, tmp_path):
    if name.endswith("yaml"): pytest.importorskip("yaml")
    (tmp_path / name).write_text(text)
    with pytest.raises(ValueError): Policy.load(tmp_path / name)
