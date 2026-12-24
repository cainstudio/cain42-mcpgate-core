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


def test_gateway_key_alone_is_not_a_default(tmp_path):
    for make in (lambda **k: ApprovalStore(b"k", **k), lambda **k: SQLiteApprovalStore(str(tmp_path / "a.db"), b"k", **k)):
        with pytest.raises(ValueError): make()
        with pytest.raises(ValueError): make(approver_keys={}, gateway_signs=True)
        make(gateway_signs=True)
