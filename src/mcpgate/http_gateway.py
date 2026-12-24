from __future__ import annotations

import ipaddress
import json
import queue
import secrets
import subprocess
import threading
import time
from dataclasses import dataclass, field
from datetime import timedelta
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from .access import Principal
from .approval import ApprovalStore
from .engine import seal_receipt
from .enforcement import enforce_tool_call
from .gateway import jsonrpc_error
from .identity import Authenticator, AuthenticationError, RejectAllAuthenticator
from .message import MethodRefused, classify
from .policy import Policy

MAX_MESSAGE_BYTES = 1024 * 1024
SUPPORTED_PROTOCOL_VERSIONS = frozenset({
    "2025-03-26",
    "2025-06-18",
    "2025-11-25",
    "2026-07-28",
})


class UpstreamError(RuntimeError):
    pass


class UpstreamProcess:
    def __init__(self, command: list[str], *, timeout: float):
        if not command:
            raise ValueError("an upstream command is required")
        self._timeout = timeout
        self._process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            text=True,
            bufsize=1,
        )
        self._messages: queue.Queue[dict[str, Any] | Exception] = queue.Queue()
        self._request_lock = threading.Lock()
        self._reader = threading.Thread(target=self._read, daemon=True)
        self._reader.start()

    def _read(self) -> None:
        assert self._process.stdout is not None
        while True:
            line = self._process.stdout.readline(MAX_MESSAGE_BYTES + 1)
            if not line:
                self._messages.put(UpstreamError("upstream closed its output"))
                return
            if len(line) > MAX_MESSAGE_BYTES or not line.endswith("\n"):
                self._messages.put(UpstreamError("upstream response exceeded size limit"))
                return
            try:
                message = json.loads(line)
            except json.JSONDecodeError as exc:
                self._messages.put(UpstreamError(f"upstream returned invalid JSON: {exc.msg}"))
                return
            if not isinstance(message, dict) or message.get("jsonrpc") != "2.0":
                self._messages.put(UpstreamError("upstream returned invalid JSON-RPC"))
                return
            self._messages.put(message)

    def request(self, message: dict[str, Any]) -> dict[str, Any]:
        request_id = message.get("id")
        with self._request_lock:
            if self._process.poll() is not None:
                raise UpstreamError("upstream is unavailable")
            assert self._process.stdin is not None
            self._process.stdin.write(json.dumps(message, ensure_ascii=False) + "\n")
            self._process.stdin.flush()
            deadline = time.monotonic() + self._timeout
            while True:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise UpstreamError("upstream request timed out")
                try:
                    item = self._messages.get(timeout=remaining)
                except queue.Empty as exc:
                    raise UpstreamError("upstream request timed out") from exc
                if isinstance(item, Exception):
                    raise item
                if item.get("id") == request_id:
                    return item

    def notify(self, message: dict[str, Any]) -> None:
        if self._process.poll() is not None:
            raise UpstreamError("upstream is unavailable")
        assert self._process.stdin is not None
        self._process.stdin.write(json.dumps(message, ensure_ascii=False) + "\n")
        self._process.stdin.flush()

    def close(self) -> None:
        if self._process.poll() is None:
            assert self._process.stdin is not None
            self._process.stdin.close()
            try:
                self._process.wait(timeout=1)
            except subprocess.TimeoutExpired:
                self._process.terminate()
                try:
                    self._process.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    self._process.kill()
                    self._process.wait()


@dataclass
class Session:
    session_id: str
    upstream: UpstreamProcess
    protocol_version: str
    owner_subject: str
    owner_tenant: str
    events: queue.Queue[dict[str, Any]] = field(default_factory=queue.Queue)


class StreamableHTTPGateway:
    """A bounded Streamable HTTP gateway for one configured upstream command."""

    def __init__(
        self,
        policy: Policy,
        upstream: list[str],
        *,
        host: str = "127.0.0.1",
        port: int = 0,
        authenticator: Authenticator | None = None,
        receipts_path: str | None = None,
        timeout: float = 10.0,
        approval_store: ApprovalStore | None = None,
        approval_ttl: timedelta = timedelta(minutes=10),
    ):
        normalized_host = host.strip().strip("[]").lower()
        try:
            is_loopback = ipaddress.ip_address(normalized_host).is_loopback
        except ValueError:
            is_loopback = normalized_host == "localhost"
        if not is_loopback:
            raise ValueError(
                "insecure remote HTTP bind refused; bind to loopback and use a TLS reverse proxy"
            )
        self.policy = policy
        self.upstream = upstream
        self.authenticator = authenticator or RejectAllAuthenticator()
        self.receipts_path = receipts_path
        self.timeout = timeout
        self.approval_store = approval_store
        self.approval_ttl = approval_ttl
        self._receipts_lock = threading.Lock()
        self._sessions: dict[str, Session] = {}
        self._sessions_lock = threading.RLock()
        self.server = ThreadingHTTPServer((host, port), _Handler)
        self.server.gateway = self  # type: ignore[attr-defined]

    @property
    def server_address(self) -> tuple[str, int]:
        return self.server.server_address[:2]

    def serve_forever(self) -> None:
        try:
            self.server.serve_forever()
        finally:
            self.close()

    def close(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        with self._sessions_lock:
            sessions = list(self._sessions.values())
            self._sessions.clear()
        for session in sessions:
            session.upstream.close()

    def _record(self, receipt: dict[str, Any]) -> None:
        if not self.receipts_path:
            return
        with self._receipts_lock:
            with Path(self.receipts_path).open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(receipt, ensure_ascii=False) + "\n")

    def _complete_approval(self, receipt: dict[str, Any], *, success: bool) -> None:
        approval = receipt.get("approval")
        if not isinstance(approval, dict) or not isinstance(approval.get("approval_id"), str):
            return
        if self.approval_store is None or receipt.get("execution_authorized") is not True:
            return
        try:
            completed = self.approval_store.complete(
                approval["approval_id"], success=success
            )
        except PermissionError:
            return
        completion = {
            "type": "cain42.mcpgate.execution.v1",
            "approval": {
                "approval_id": completed.approval_id,
                "state": completed.state,
            },
            "execution": "completed" if success else "failed",
        }
        self._record(seal_receipt(completion))

    def approve_approval(self, approval_id: str, approver: Principal, *, signature: str | None = None):
        if self.approval_store is None:
            raise PermissionError("approval authority is not configured")
        approval = self.approval_store.approve(approval_id, approver, signature=signature)
        self._record(seal_receipt({
            "type": "cain42.mcpgate.approval.v1",
            "approval": {
                "approval_id": approval.approval_id,
                "state": approval.state,
                "approver": approval.approver,
            },
        }))
        return approval

    def deny_approval(self, approval_id: str, approver: Principal):
        if self.approval_store is None:
            raise PermissionError("approval authority is not configured")
        approval = self.approval_store.deny(approval_id, approver)
        self._record(seal_receipt({
            "type": "cain42.mcpgate.approval.v1",
            "approval": {"approval_id": approval.approval_id, "state": approval.state},
        }))
        return approval

    def revoke_approval(self, approval_id: str):
        if self.approval_store is None:
            raise PermissionError("approval authority is not configured")
        approval = self.approval_store.revoke(approval_id)
        self._record(seal_receipt({
            "type": "cain42.mcpgate.approval.v1",
            "approval": {"approval_id": approval.approval_id, "state": approval.state},
        }))
        return approval

    def _new_session(self, initialize: dict[str, Any], principal: Principal) -> tuple[Session, dict[str, Any]]:
        params = initialize.get("params")
        if not isinstance(params, dict):
            raise ValueError("initialize params must be an object")
        version = params.get("protocolVersion")
        if version not in SUPPORTED_PROTOCOL_VERSIONS:
            raise ValueError("unsupported MCP protocol version")
        upstream = UpstreamProcess(self.upstream, timeout=self.timeout)
        try:
            response = upstream.request(initialize)
            if "error" in response:
                raise UpstreamError("upstream rejected initialization")
        except Exception:
            upstream.close()
            raise
        session = Session(
            secrets.token_urlsafe(24),
            upstream,
            version,
            principal.subject,
            principal.tenant,
        )
        with self._sessions_lock:
            self._sessions[session.session_id] = session
        return session, response

    def get_session(self, session_id: str | None) -> Session | None:
        if not session_id:
            return None
        with self._sessions_lock:
            return self._sessions.get(session_id)

    def delete_session(self, session_id: str) -> bool:
        with self._sessions_lock:
            session = self._sessions.pop(session_id, None)
        if session is None:
            return False
        session.upstream.close()
        return True


class _Handler(BaseHTTPRequestHandler):
    server_version = "MCPGate/0.2"

    @property
    def gateway(self) -> StreamableHTTPGateway:
        return self.server.gateway  # type: ignore[attr-defined]

    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send_json(self, status: int, payload: dict[str, Any], *, session_id: str | None = None) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        if session_id:
            self.send_header("Mcp-Session-Id", session_id)
            self.send_header("MCP-Protocol-Version", self.gateway.get_session(session_id).protocol_version)
        self.end_headers()
        self.wfile.write(body)

    def _send_sse(self, status: int, payload: dict[str, Any], *, session_id: str | None = None) -> None:
        body = f"event: message\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n".encode()
        self.send_response(status)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Content-Length", str(len(body)))
        if session_id:
            self.send_header("Mcp-Session-Id", session_id)
            self.send_header("MCP-Protocol-Version", self.gateway.get_session(session_id).protocol_version)
        self.end_headers()
        self.wfile.write(body)

    def _error(self, status: int, request_id: Any, code: int, message: str) -> None:
        self._send_json(status, jsonrpc_error(request_id, code, message))

    @staticmethod
    def _modernize_result(response: dict[str, Any]) -> dict[str, Any]:
        result = response.get("result")
        if not isinstance(result, dict):
            return response
        result = dict(result)
        result.setdefault("resultType", "complete")
        if "tools" in result or "resources" in result or "prompts" in result:
            result.setdefault("ttlMs", 0)
            result.setdefault("cacheScope", "private")
        updated = dict(response)
        updated["result"] = result
        return updated

    def _authenticate(self):
        try:
            return self.gateway.authenticator.authenticate(self.headers)
        except AuthenticationError as exc:
            self._error(HTTPStatus.UNAUTHORIZED, None, -32000, str(exc))
            return None

    def _handle_stateless_modern(self, message: dict[str, Any], principal: Principal) -> None:
        """Handle 2026 requests, whose transport does not use server sessions."""
        if classify(message) == "police":
            params = message.get("params", {})
            metadata = params.get("_meta", {}) if isinstance(params, dict) else {}
            approval_meta = metadata.get("mcpgate", {}) if isinstance(metadata, dict) else {}
            try:
                decision, receipt = enforce_tool_call(
                    self.gateway.policy,
                    message,
                    actor=principal.subject,
                    context={
                        "method": message.get("method"),
                        "tenant": principal.tenant,
                        "identity_kind": principal.kind,
                    },
                    principal=principal,
                    approval_store=self.gateway.approval_store,
                    approval_id=(
                        approval_meta.get("approval_id")
                        if isinstance(approval_meta, dict)
                        and isinstance(approval_meta.get("approval_id"), str)
                        else None
                    ),
                    approval_ttl=self.gateway.approval_ttl,
                )
            except ValueError as exc:
                self._error(HTTPStatus.BAD_REQUEST, message.get("id"), -32602, str(exc))
                return
            self.gateway._record(receipt)
            authorized = receipt.get("execution_authorized") is True
            if decision.decision != "allow" and not authorized:
                self._send_json(
                    HTTPStatus.OK,
                    jsonrpc_error(
                        message.get("id"),
                        -32001,
                        f"MCPGate {decision.decision}: {decision.reason}",
                        {"decision": receipt["decision"], "approval": receipt.get("approval")},
                    ),
                )
                return

        upstream = UpstreamProcess(self.gateway.upstream, timeout=self.gateway.timeout)
        try:
            initialize = {
                "jsonrpc": "2.0",
                "id": "__mcpgate_initialize__",
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-11-25",
                    "capabilities": {},
                    "clientInfo": {"name": "MCPGate", "version": "0.2"},
                },
            }
            initialized = upstream.request(initialize)
            if "error" in initialized:
                self._error(HTTPStatus.BAD_GATEWAY, message.get("id"), -32002, "upstream initialization failed")
                return
            upstream_message = dict(message)
            if isinstance(message.get("params"), dict):
                upstream_params = dict(message["params"])
                upstream_params.pop("_meta", None)
                upstream_message["params"] = upstream_params
            if "id" in message:
                response = upstream.request(upstream_message)
                response = self._modernize_result(response)
                if classify(message) == "police":
                    self.gateway._complete_approval(receipt, success="error" not in response)
                if self.headers.get("Accept", "").find("text/event-stream") >= 0:
                    self._send_sse(HTTPStatus.OK, response)
                else:
                    self._send_json(HTTPStatus.OK, response)
            else:
                upstream.notify(upstream_message)
                self.send_response(HTTPStatus.ACCEPTED)
                self.end_headers()
        except UpstreamError as exc:
            if classify(message) == "police":
                self.gateway._complete_approval(receipt, success=False)
            self._error(HTTPStatus.BAD_GATEWAY, message.get("id"), -32002, str(exc))
        finally:
            upstream.close()

    def _read_message(self) -> dict[str, Any] | None:
        length = self.headers.get("Content-Length")
        try:
            size = int(length) if length is not None else -1
        except ValueError:
            size = -1
        if size < 0 or size > MAX_MESSAGE_BYTES:
            self._error(HTTPStatus.BAD_REQUEST, None, -32600, "invalid or oversized request")
            return None
        try:
            payload = json.loads(self.rfile.read(size))
        except json.JSONDecodeError:
            self._error(HTTPStatus.BAD_REQUEST, None, -32700, "parse error")
            return None
        if not isinstance(payload, dict) or payload.get("jsonrpc") != "2.0":
            self._error(HTTPStatus.BAD_REQUEST, payload.get("id") if isinstance(payload, dict) else None, -32600, "invalid JSON-RPC request")
            return None
        try:
            classify(payload)
        except ValueError as exc:
            code = -32601 if isinstance(exc, MethodRefused) else -32600
            self._error(HTTPStatus.BAD_REQUEST, payload.get("id"), code, str(exc))
            return None
        return payload

    def do_POST(self) -> None:
        if urlsplit(self.path).path != "/mcp":
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        principal = self._authenticate()
        if principal is None:
            return
        message = self._read_message()
        if message is None:
            return
        requested_version = (
            message.get("params", {}).get("protocolVersion")
            if isinstance(message.get("params"), dict)
            else None
        )
        session_id = self.headers.get("Mcp-Session-Id")
        if message.get("method") == "server/discover" and not session_id:
            try:
                probe = UpstreamProcess(self.gateway.upstream, timeout=self.gateway.timeout)
                try:
                    response = probe.request(message)
                finally:
                    probe.close()
                self._send_json(HTTPStatus.OK, response)
            except UpstreamError as exc:
                self._error(HTTPStatus.BAD_GATEWAY, message.get("id"), -32002, str(exc))
            return
        if message.get("method") == "initialize":
            if session_id:
                self._error(HTTPStatus.BAD_REQUEST, message.get("id"), -32600, "session already supplied for initialize")
                return
            try:
                session, response = self.gateway._new_session(message, principal)
            except ValueError as exc:
                self._error(HTTPStatus.BAD_REQUEST, message.get("id"), -32602, str(exc))
                return
            except UpstreamError as exc:
                self._error(HTTPStatus.BAD_GATEWAY, message.get("id"), -32002, str(exc))
                return
            if self.headers.get("Accept", "").find("text/event-stream") >= 0:
                self._send_sse(HTTPStatus.OK, response, session_id=session.session_id)
            else:
                self._send_json(HTTPStatus.OK, response, session_id=session.session_id)
            return

        if not session_id and self.headers.get("MCP-Protocol-Version") == "2026-07-28":
            self._handle_stateless_modern(message, principal)
            return

        session = self.gateway.get_session(session_id)
        if session is None:
            self._error(HTTPStatus.NOT_FOUND, message.get("id"), -32001, "invalid or missing session")
            return
        if session.owner_subject != principal.subject or session.owner_tenant != principal.tenant:
            self._error(HTTPStatus.NOT_FOUND, message.get("id"), -32001, "invalid or missing session")
            return
        if requested_version and requested_version != session.protocol_version:
            self._error(HTTPStatus.BAD_REQUEST, message.get("id"), -32602, "protocol version does not match session")
            return
        method = message.get("method")
        policed = classify(message) == "police"
        if policed:
            params = message.get("params", {})
            metadata = params.get("_meta", {}) if isinstance(params, dict) else {}
            approval_meta = metadata.get("mcpgate", {}) if isinstance(metadata, dict) else {}
            try:
                decision, receipt = enforce_tool_call(
                    self.gateway.policy,
                    message,
                    actor=principal.subject,
                    context={"method": method, "tenant": principal.tenant, "identity_kind": principal.kind},
                    principal=principal,
                    approval_store=self.gateway.approval_store,
                    approval_id=(
                        approval_meta.get("approval_id")
                        if isinstance(approval_meta, dict)
                        and isinstance(approval_meta.get("approval_id"), str)
                        else None
                    ),
                    approval_ttl=self.gateway.approval_ttl,
                )
            except ValueError as exc:
                self._error(HTTPStatus.BAD_REQUEST, message.get("id"), -32602, str(exc))
                return
            self.gateway._record(receipt)
            authorized = receipt.get("execution_authorized") is True
            if decision.decision != "allow" and not authorized:
                if "id" not in message:
                    self.send_response(HTTPStatus.ACCEPTED)
                    self.end_headers()
                    return
                self._send_json(
                    HTTPStatus.OK,
                    jsonrpc_error(
                        message.get("id"), -32001,
                        f"MCPGate {decision.decision}: {decision.reason}",
                        {"decision": receipt["decision"], "approval": receipt.get("approval")},
                    ),
                )
                return
        try:
            if "id" in message:
                response = session.upstream.request(message)
                if policed:
                    self.gateway._complete_approval(receipt, success="error" not in response)
                if self.headers.get("Accept", "").find("text/event-stream") >= 0:
                    self._send_sse(HTTPStatus.OK, response, session_id=session.session_id)
                else:
                    self._send_json(HTTPStatus.OK, response, session_id=session.session_id)
            else:
                session.upstream.notify(message)
                self.send_response(HTTPStatus.ACCEPTED)
                self.end_headers()
        except UpstreamError as exc:
            if policed:
                self.gateway._complete_approval(receipt, success=False)
            self.gateway.delete_session(session.session_id)
            self._error(HTTPStatus.BAD_GATEWAY, message.get("id"), -32002, str(exc))

    def do_GET(self) -> None:
        if urlsplit(self.path).path != "/mcp":
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        principal = self._authenticate()
        if principal is None:
            return
        session = self.gateway.get_session(self.headers.get("Mcp-Session-Id"))
        if session is None:
            self._error(HTTPStatus.NOT_FOUND, None, -32001, "invalid or missing session")
            return
        if session.owner_subject != principal.subject or session.owner_tenant != principal.tenant:
            self._error(HTTPStatus.NOT_FOUND, None, -32001, "invalid or missing session")
            return
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/event-stream")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Mcp-Session-Id", session.session_id)
        self.end_headers()
        deadline = time.monotonic() + 30
        while time.monotonic() < deadline:
            try:
                event = session.events.get(timeout=1)
            except queue.Empty:
                self.wfile.write(b": keepalive\n\n")
                self.wfile.flush()
                continue
            self.wfile.write(f"event: message\ndata: {json.dumps(event)}\n\n".encode())
            self.wfile.flush()

    def do_DELETE(self) -> None:
        if urlsplit(self.path).path != "/mcp":
            self.send_error(HTTPStatus.NOT_FOUND)
            return
        principal = self._authenticate()
        if principal is None:
            return
        session_id = self.headers.get("Mcp-Session-Id")
        session = self.gateway.get_session(session_id)
        if (
            session is None
            or session.owner_subject != principal.subject
            or session.owner_tenant != principal.tenant
            or not self.gateway.delete_session(session_id)
        ):
            self._error(HTTPStatus.NOT_FOUND, None, -32001, "invalid or missing session")
            return
        self.send_response(HTTPStatus.NO_CONTENT)
        self.end_headers()
