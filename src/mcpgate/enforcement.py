from __future__ import annotations

from typing import Any

from .engine import Decision, evaluate, make_receipt
from .policy import Policy


def enforce_tool_call(
    policy: Policy,
    message: dict[str, Any],
    *,
    actor: str | None,
    context: dict[str, Any],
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
    return decision, make_receipt(
        decision, tool, arguments, actor=actor, context=context
    )
