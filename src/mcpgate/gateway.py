from __future__ import annotations

import json
import subprocess
import sys
import threading
from pathlib import Path
from typing import Any, TextIO

from .engine import evaluate, make_receipt
from .policy import Policy


def jsonrpc_error(request_id: Any, code: int, message: str, data: Any = None) -> dict[str, Any]:
    error: dict[str, Any] = {"code": code, "message": message}
    if data is not None:
        error["data"] = data
    return {"jsonrpc": "2.0", "id": request_id, "error": error}


class StdioGateway:
    """Fail-closed JSON-RPC stdio intermediary for an upstream MCP server.

    The gateway never invokes a shell. It starts the configured upstream command,
    evaluates tool calls before forwarding them, and relays upstream responses.
    """

    def __init__(
        self,
        policy: Policy,
        upstream: list[str],
        *,
        receipts_path: str | None = None,
        stdin: TextIO = sys.stdin,
        stdout: TextIO = sys.stdout,
    ) -> None:
        if not upstream:
            raise ValueError("an upstream command is required")
        self.policy = policy
        self.upstream = upstream
        self.receipts_path = receipts_path
        self.stdin = stdin
        self.stdout = stdout
        self._write_lock = threading.Lock()
        self._receipt_lock = threading.Lock()

    def _emit(self, message: dict[str, Any]) -> None:
        with self._write_lock:
            self.stdout.write(json.dumps(message, ensure_ascii=False) + "\n")
            self.stdout.flush()

    def _record(self, receipt: dict[str, Any]) -> None:
        if not self.receipts_path:
            return
        with self._receipt_lock:
            with Path(self.receipts_path).open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(receipt, ensure_ascii=False) + "\n")

    def _relay_upstream(self, process: subprocess.Popen[str]) -> None:
        assert process.stdout is not None
        for line in process.stdout:
            if not line.strip():
                continue
            try:
                message = json.loads(line)
            except json.JSONDecodeError:
                self._emit(jsonrpc_error(None, -32603, "Upstream returned invalid JSON"))
                continue
            if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
                self._emit(jsonrpc_error(None, -32603, "Upstream returned invalid JSON-RPC"))
                continue
            self._emit(message)

    def _tool_call(self, message: dict[str, Any]) -> tuple[str, dict[str, Any]] | None:
        params = message.get("params")
        if not isinstance(params, dict):
            self._emit(jsonrpc_error(message.get("id"), -32602, "Invalid params: expected an object"))
            return None
        tool = params.get("name") or params.get("tool")
        arguments = params.get("arguments") if "arguments" in params else params.get("args", {})
        if not isinstance(tool, str) or not tool:
            self._emit(jsonrpc_error(message.get("id"), -32602, "Invalid params: tool name is required"))
            return None
        if not isinstance(arguments, dict):
            self._emit(jsonrpc_error(message.get("id"), -32602, "Invalid params: arguments must be an object"))
            return None
        return tool, arguments

    def run(self) -> int:
        process = subprocess.Popen(
            self.upstream,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=None,
            text=True,
            bufsize=1,
        )
        assert process.stdin is not None
        relay = threading.Thread(target=self._relay_upstream, args=(process,), daemon=True)
        relay.start()
        try:
            for raw_line in self.stdin:
                if not raw_line.strip():
                    continue
                try:
                    message = json.loads(raw_line)
                except json.JSONDecodeError as exc:
                    self._emit(jsonrpc_error(None, -32700, f"Parse error: {exc.msg}"))
                    continue
                if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
                    request_id = message.get("id") if isinstance(message, dict) else None
                    self._emit(jsonrpc_error(request_id, -32600, "Invalid JSON-RPC request"))
                    continue

                method = message.get("method")
                if method == "tools/call":
                    parsed = self._tool_call(message)
                    if parsed is None:
                        continue
                    tool, arguments = parsed
                    metadata = message.get("meta")
                    actor = metadata.get("actor") if isinstance(metadata, dict) else None
                    decision = evaluate(
                        self.policy,
                        tool,
                        arguments,
                        actor=actor if isinstance(actor, str) else None,
                        context={"method": method},
                    )
                    receipt = make_receipt(
                        decision,
                        tool,
                        arguments,
                        actor=actor if isinstance(actor, str) else None,
                        context={"method": method},
                    )
                    self._record(receipt)
                    if decision.decision != "allow":
                        if "id" in message:
                            self._emit(
                                jsonrpc_error(
                                    message.get("id"),
                                    -32001,
                                    f"MCPGate {decision.decision}: {decision.reason}",
                                    receipt["decision"],
                                )
                            )
                        continue

                if process.poll() is not None:
                    if "id" in message:
                        self._emit(jsonrpc_error(message.get("id"), -32002, "Upstream is unavailable"))
                    continue
                process.stdin.write(json.dumps(message, ensure_ascii=False) + "\n")
                process.stdin.flush()
        finally:
            process.stdin.close()
            if process.poll() is None:
                try:
                    process.wait(timeout=2)
                except subprocess.TimeoutExpired:
                    process.terminate()
                    try:
                        process.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
            relay.join(timeout=2)
        return 0
