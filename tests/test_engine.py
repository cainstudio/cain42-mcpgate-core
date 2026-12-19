import json
from mcpgate.policy import Policy
from mcpgate.engine import evaluate, make_receipt


def test_default_deny_when_no_rule_matches():
    policy = Policy.from_dict({"version":"1","name":"t","default":"deny","rules":[]})
    d = evaluate(policy, "shell", {"command":"ls"})
    assert d.decision == "deny"
    assert d.rule_id is None


def test_allow_rule_matches():
    policy = Policy.from_dict({
        "version":"1","name":"t","default":"deny",
        "rules":[{"id":"r1","tool":"read_file","action":"allow","when":{"args.path":{"starts_with":"/workspace/"}},"reason":"ok"}]
    })
    d = evaluate(policy, "read_file", {"path":"/workspace/a.txt"})
    assert d.decision == "allow"
    assert d.rule_id == "r1"


def test_protected_environment_is_denied_before_workspace_allow():
    policy = Policy.load("policies/examples/default-deny.json")
    d = evaluate(policy, "read_file", {"path": "/workspace/.env"})
    assert d.decision == "deny"
    assert d.rule_id == "deny-protected-environment"


def test_require_approval_rule():
    policy = Policy.from_dict({
        "version":"1","name":"t","default":"deny",
        "rules":[{"id":"net","tool":"http_request","action":"require_approval"}]
    })
    d = evaluate(policy, "http_request", {"url":"https://example.com"})
    assert d.decision == "require_approval"


def test_glob_tool_match():
    policy = Policy.from_dict({
        "version":"1","name":"t","default":"deny",
        "rules":[{"id":"g","tool":"git_*","action":"deny","reason":"no git"}]
    })
    d = evaluate(policy, "git_push", {"remote":"origin"})
    assert d.decision == "deny"
    assert d.rule_id == "g"


def test_receipt_contains_hash_and_request():
    policy = Policy.from_dict({"version":"1","name":"t","default":"allow","rules":[]})
    d = evaluate(policy, "ping", {"x":1}, actor="agent:a")
    r = make_receipt(d, "ping", {"x":1}, actor="agent:a")
    assert r["type"] == "cain42.mcpgate.decision.v1"
    assert len(r["receipt_sha256"]) == 64
    assert r["request"]["tool"] == "ping"
    # stable hash for same decision payload shape
    json.dumps(r)
