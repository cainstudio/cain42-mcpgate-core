from __future__ import annotations

from typing import Any
from datetime import timedelta

from .access import Principal
from .approval import ApprovalStore
from .engine import Decision, evaluate, make_receipt
from .policy import Policy


def enforce_tool_call(
    policy: Policy,
    message: dict[str, Any],
    *,
    actor: str | None,
    context: dict[str, Any],
    principal: Principal | None = None,
    approval_store: ApprovalStore | None = None,
    approval_id: str | None = None,
    approval_ttl: timedelta = timedelta(minutes=10),
) -> tuple[Decision, dict[str, Any]]:
    """Evaluate one JSON-RPC tools/call using the shared security path."""
    params = message.get("params")
    if not isinstance(params, dict):
        raise ValueError("Invalid params: expected an object")
    tool = params.get("name") or params.get("tool")
    arguments = params.get("arguments") if "arguments" in params else params.get("args", {})
    if not isinstance(tool, str) or not tool:
        raise ValueError("Invalid params: tool name is required")
    if not isinstance(arguments, dict):
        raise ValueError("Invalid params: arguments must be an object")
    decision = evaluate(policy, tool, arguments, actor=actor, context=context)
    receipt = make_receipt(
        decision, tool, arguments, actor=actor, context=context
    )
    if decision.decision != "require_approval":
        return decision, receipt
    if principal is None or approval_store is None:
        receipt["approval"] = {"state": "DENIED", "reason": "approval authority is not configured"}
        receipt["execution_authorized"] = False
        return decision, _reseal(receipt)

    approval_context = {
        **context,
        "policy_name": policy.name,
        "policy_version": policy.version,
        "rule_id": decision.rule_id,
    }
    try:
        if approval_id is None:
            approval = approval_store.create(
                principal, tool, arguments, required_role="approver",
                policy_context=approval_context, ttl=approval_ttl,
            )
            receipt["approval"] = {
                "approval_id": approval.approval_id,
                "state": approval.state,
                "expires_at": approval.expires_at.isoformat(),
            }
            receipt["execution_authorized"] = False
        else:
            approval = approval_store.claim(
                approval_id, principal, tool, arguments,
                policy_context=approval_context,
            )
            receipt["approval"] = {
                "approval_id": approval.approval_id,
                "state": approval.state,
                "expires_at": approval.expires_at.isoformat(),
            }
            receipt["execution_authorized"] = True
    except PermissionError as exc:
        receipt["approval"] = {
            "approval_id": approval_id,
            "state": "DENIED",
            "reason": str(exc),
        }
        receipt["execution_authorized"] = False
    return decision, _reseal(receipt)


def _reseal(receipt: dict[str, Any]) -> dict[str, Any]:
    from .engine import seal_receipt

    return seal_receipt(receipt)
