from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any

from .policy import Policy


@dataclass
class Decision:
    decision: str  # allow|deny|require_approval
    tool: str
    rule_id: str | None
    reason: str
    policy_name: str
    policy_source: str
    timestamp: str
    request_sha256: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _sha256_obj(obj: Any) -> str:
    payload = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def evaluate(policy: Policy, tool: str, args: dict[str, Any] | None = None, *, actor: str | None = None, context: dict[str, Any] | None = None) -> Decision:
    args = args or {}
    context = context or {}
    request = {"tool": tool, "args": args, "actor": actor, "context": context}
    request_hash = _sha256_obj(request)

    matched_rule = None
    for rule in policy.rules:
        if rule.matches(tool, args):
            matched_rule = rule
            break

    if matched_rule is None:
        decision = policy.default
        rule_id = None
        reason = f"No matching rule; policy default is '{policy.default}'"
    else:
        decision = matched_rule.action
        rule_id = matched_rule.id
        reason = matched_rule.reason or f"Matched rule '{matched_rule.id}'"

    return Decision(
        decision=decision,
        tool=tool,
        rule_id=rule_id,
        reason=reason,
        policy_name=policy.name,
        policy_source=policy.source,
        timestamp=datetime.now(timezone.utc).isoformat(),
        request_sha256=request_hash,
    )


def make_receipt(decision: Decision, tool: str, args: dict[str, Any] | None = None, *, actor: str | None = None, context: dict[str, Any] | None = None) -> dict[str, Any]:
    args = args or {}
    context = context or {}
    receipt = {
        "type": "cain42.mcpgate.decision.v1",
        "decision": decision.to_dict(),
        "request": {
            "tool": tool,
            "args": args,
            "actor": actor,
            "context": context,
        },
    }
    return seal_receipt(receipt)


def seal_receipt(receipt: dict[str, Any]) -> dict[str, Any]:
    receipt.pop("receipt_sha256", None)
    receipt["receipt_sha256"] = _sha256_obj(receipt)
    return receipt
