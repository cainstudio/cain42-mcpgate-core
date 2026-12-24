from __future__ import annotations

import hashlib
import hmac
import json
import os
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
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

    # The strictest matching rule wins, so an allow rule placed above a deny rule cannot switch it off. Among equally
    # strict rules the first one is reported. A deny for every tool without conditions is a fallback, like `default`.
    strict = {"deny": 0, "require_approval": 1, "allow": 2}
    matches = [rule for rule in policy.rules if rule.matches(tool, args)]
    specific = [rule for rule in matches if not (rule.action == "deny" and rule.tool == "*" and not rule.when)]
    matched_rule = min(specific or matches, key=lambda rule: strict.get(rule.action, 0), default=None)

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


RECEIPT_KEY_ENV = "MCPGATE_RECEIPT_KEY_FILE"


def load_receipt_key() -> bytes | None:
    """Read the receipt key named by MCPGATE_RECEIPT_KEY_FILE; a bad key file is an error."""
    name = os.environ.get(RECEIPT_KEY_ENV)
    if not name:
        return None
    key = Path(name).read_bytes().strip()
    if len(key) < 32:
        raise ValueError(f"{RECEIPT_KEY_ENV} must name a file with at least 32 bytes")
    return key


def seal_receipt(receipt: dict[str, Any], key: bytes | None = None) -> dict[str, Any]:
    """Add the content digest and, when a key is configured, an HMAC that proves origin.

    The digest alone detects accidental change only: anyone can recompute it.
    """
    key = key or load_receipt_key()
    receipt.pop("receipt_sha256", None)
    receipt.pop("receipt_hmac_sha256", None)
    receipt["receipt_sha256"] = _sha256_obj(receipt)
    if key:
        receipt["receipt_hmac_sha256"] = hmac.new(
            key, receipt["receipt_sha256"].encode("ascii"), hashlib.sha256
        ).hexdigest()
    return receipt
