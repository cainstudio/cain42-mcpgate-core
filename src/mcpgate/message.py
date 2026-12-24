"""Fail-closed classification of one client JSON-RPC message, shared by every transport.

Only the exact methods below reach the upstream. Anything else, including look-alikes such as
"Tools/Call" or "tools/call ", is refused: an upstream that is lenient about names must never see
a call that MCPGate did not evaluate.
"""
from __future__ import annotations

import json
import re
import unicodedata
from typing import Any

# Carry no request for data or side effects outside the protocol itself.
PASS_METHODS = frozenset({
    "initialize", "ping", "server/discover", "tools/list", "resources/list",
    "resources/templates/list", "prompts/list", "logging/setLevel", "completion/complete",
})
PASS_NOTIFICATIONS = frozenset({
    "notifications/initialized", "notifications/cancelled", "notifications/progress",
    "notifications/roots/list_changed",
})
# Evaluated by the policy as if the method were a tool whose arguments are the params.
POLICED_METHODS = frozenset({
    "resources/read", "resources/subscribe", "resources/unsubscribe", "prompts/get",
})
TOOL_CALL = "tools/call"
_TOOL_NAME = re.compile(r"[A-Za-z0-9_./:\-]{1,128}")


class MethodRefused(ValueError):
    """The method is not one MCPGate can mediate (JSON-RPC -32601)."""


def _fold(key: str) -> str:
    return unicodedata.normalize("NFKC", key).casefold().strip()


def _check_keys(obj: dict[str, Any], reserved: tuple[str, ...], where: str) -> None:
    """Refuse keys that a case-insensitive JSON reader could confuse with each other."""
    seen: set[str] = set()
    for key in obj:
        folded = _fold(key)
        if folded in seen or (folded in reserved and key != folded):
            raise ValueError(f"Invalid {where}: ambiguous key {key!r}")
        seen.add(folded)


def _check_nested(value: Any, where: str) -> None:
    if isinstance(value, dict):
        _check_keys(value, (), where)
        for item in value.values():
            _check_nested(item, where)
    elif isinstance(value, list):
        for item in value:
            _check_nested(item, where)


def tool_call_parts(params: Any) -> tuple[str, dict[str, Any]]:
    """Return the one unambiguous (tool, arguments) pair, or raise ValueError."""
    if not isinstance(params, dict):
        raise ValueError("Invalid params: expected an object")
    _check_keys(params, ("name", "tool", "arguments", "args"), "params")
    if "name" in params and "tool" in params:
        raise ValueError("Invalid params: give either name or tool, not both")
    if "arguments" in params and "args" in params:
        raise ValueError("Invalid params: give either arguments or args, not both")
    tool = params.get("name", params.get("tool"))
    arguments = params.get("arguments", params.get("args", {}))
    if not isinstance(tool, str) or not tool:
        raise ValueError("Invalid params: tool name is required")
    if not _TOOL_NAME.fullmatch(tool):
        raise ValueError("Invalid params: tool name has unsupported characters")
    if not isinstance(arguments, dict):
        raise ValueError("Invalid params: arguments must be an object")
    _check_nested(arguments, "arguments")
    return tool, arguments


def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    found = dict(pairs)
    if len(found) != len(pairs):
        raise ValueError("duplicate key")
    return found


def _constant(name: str) -> Any:
    raise ValueError(f"{name} is not JSON")


def strict_json(text: str | bytes) -> Any:
    """Parse JSON that has only one reading. Two parsers may pick different values for a repeated key.

    Raises ValueError for repeated keys, NaN, Infinity, bad UTF-8 and nesting that is too deep."""
    try:
        return json.loads(text, object_pairs_hook=_pairs, parse_constant=_constant)
    except RecursionError:
        raise ValueError("nested too deeply") from None


def classify(message: dict[str, Any]) -> str:
    """Return "pass" (forward) or "police" (evaluate first); raise for everything else."""
    _check_keys(message, ("jsonrpc", "id", "method", "params", "result", "error"), "request")
    if "method" not in message:
        # A client's reply to a server-initiated request.
        if "id" in message and ("result" in message) != ("error" in message):
            return "pass"
        raise ValueError("Invalid request: method is required")
    method = message["method"]
    if not isinstance(method, str):
        raise ValueError("Invalid request: method must be a string")
    if method == TOOL_CALL or method in POLICED_METHODS:
        return "police"
    if method in PASS_METHODS or (method in PASS_NOTIFICATIONS and "id" not in message):
        return "pass"
    raise MethodRefused(f"MCPGate refuses unsupported method {method!r}")


def subject_of(message: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """What the policy evaluates for a policed message."""
    method = message["method"]
    if method == TOOL_CALL:
        return tool_call_parts(message.get("params"))
    params = message.get("params")
    if not isinstance(params, dict):
        raise ValueError("Invalid params: expected an object")
    _check_nested(params, "params")
    return method, {key: value for key, value in params.items() if key != "_meta"}
