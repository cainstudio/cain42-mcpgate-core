from __future__ import annotations

import json
import subprocess
import sys
import threading
from datetime import timedelta
from pathlib import Path
from typing import Any, TextIO

from .access import Principal
from .approval import ApprovalStore
from .engine import seal_receipt
from .enforcement import enforce_tool_call
from .message import MethodRefused, classify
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
        approval_store: ApprovalStore | None = None,
        principal: Principal | None = None,
        approval_ttl: timedelta = timedelta(minutes=10),
    ) -> None:
        if not upstream:
            raise ValueError("an upstream command is required")
        self.policy = policy
        self.upstream = upstream
        self.receipts_path = receipts_path
        self.stdin = stdin
        self.stdout = stdout
        self.approval_store = approval_store
        self.principal = principal or Principal("stdio-client", kind="local", tenant="local")
        self.approval_ttl = approval_ttl
        self._write_lock = threading.Lock()
        self._receipt_lock = threading.Lock()
        self._approval_requests: dict[Any, str] = {}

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
            approval_id = self._approval_requests.pop(message.get("id"), None)
            if approval_id and self.approval_store is not None:
                try:
                    approval = self.approval_store.complete(
                        approval_id, success="error" not in message
                    )
                    completion = {
                        "type": "cain42.mcpgate.execution.v1",
                        "approval": {
                            "approval_id": approval.approval_id,
                            "state": approval.state,
                        },
                        "execution": "completed" if "error" not in message else "failed",
                    }
                    self._record(seal_receipt(completion))
                except PermissionError:
                    pass
            self._emit(message)
        for request_id, approval_id in list(self._approval_requests.items()):
            if self.approval_store is not None:
                try:
                    approval = self.approval_store.complete(approval_id, success=False)
                    self._record(seal_receipt({
                        "type": "cain42.mcpgate.execution.v1",
                        "approval": {
                            "approval_id": approval.approval_id,
                            "state": approval.state,
                        },
                        "execution": "failed",
                    }))
                except PermissionError:
                    pass
            self._approval_requests.pop(request_id, None)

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
                try:
                    policed = classify(message) == "police"
                except ValueError as exc:
                    code = -32601 if isinstance(exc, MethodRefused) else -32600
                    self._emit(jsonrpc_error(message.get("id"), code, str(exc)))
                    continue
                if policed:
                    params = message.get("params")
                    metadata = (
                        params.get("_meta")
                        if isinstance(params, dict) and isinstance(params.get("_meta"), dict)
                        else message.get("meta")
                    )
                    approval_id = (
                        metadata.get("mcpgate", {}).get("approval_id")
                        if isinstance(metadata, dict)
                        and isinstance(metadata.get("mcpgate"), dict)
                        else None
                    )
                    try:
                        decision, receipt = enforce_tool_call(
                            self.policy,
                            message,
                            actor=self.principal.subject,
                            context={
                                "method": method,
                                "tenant": self.principal.tenant,
                                "identity_kind": self.principal.kind,
                            },
                            principal=self.principal,
                            approval_store=self.approval_store,
                            approval_id=approval_id if isinstance(approval_id, str) else None,
                            approval_ttl=self.approval_ttl,
                        )
                    except ValueError as exc:
                        self._emit(jsonrpc_error(message.get("id"), -32602, str(exc)))
                        continue
                    self._record(receipt)
                    authorized = receipt.get("execution_authorized") is True
                    if decision.decision != "allow" and not authorized:
                        if "id" in message:
                            self._emit(
                                jsonrpc_error(
                                    message.get("id"),
                                    -32001,
                                    f"MCPGate {decision.decision}: {decision.reason}",
                                    {"decision": receipt["decision"], "approval": receipt.get("approval")},
                                )
                            )
                        continue
                    if authorized and "id" in message:
                        approval = receipt.get("approval")
                        if isinstance(approval, dict) and isinstance(approval.get("approval_id"), str):
                            self._approval_requests[message["id"]] = approval["approval_id"]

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
