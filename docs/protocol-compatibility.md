# MCP protocol compatibility

MCPGate Core's evolution branch includes a narrow stdio mediation boundary, but
is **not** yet a complete MCP client, server, or transport implementation.

| Area | Status | Evidence |
|---|---|---|
| Newline-delimited JSON input | Implemented and tested | `mcpgate proxy`, `tests/test_cli.py` |
| JSON-RPC 2.0 request validation | Implemented and tested | `src/mcpgate/cli.py`, `tests/test_cli.py` |
| `tools/call` policy filtering | Implemented and tested | `src/mcpgate/cli.py`, `tests/test_cli.py` |
| stdio process launching and downstream routing | Implemented for newline JSON-RPC mediation | `src/mcpgate/gateway.py`, `tests/test_gateway.py` |
| Streamable HTTP | Implemented for bounded POST/GET/DELETE sessions | `src/mcpgate/http_gateway.py`, `tests/test_http_gateway.py` |
| MCP initialization/version negotiation | Implemented for `2025-03-26`, `2025-06-18`, `2025-11-25`, and `2026-07-28`; upstream response is relayed | `StreamableHTTPGateway._new_session` |
| Tool discovery and schema validation | Tool discovery is relayed; JSON-RPC shape is validated but tool schemas are not | `tests/test_http_gateway.py` |
| Resources and prompts | Not implemented | No handlers |
| Progress, cancellation, elicitation | Not implemented | No session transport |
| OAuth/OIDC MCP authorization | Not implemented; local bearer adapter only | `src/mcpgate/identity.py` |
| Official MCP Python SDK interoperability | Tested with `mcp==2.4.0` over HTTP and stdio | `tests/test_sdk_interop.py`, `evidence/protocol-conformance-matrix.json` |
| Approval-required tool execution | Implemented for shared HTTP/stdio enforcement; pending calls do not reach upstream | `src/mcpgate/enforcement.py`, `tests/test_approval_gateway.py` |

The implementation was compared against the official MCP specification
(`2026-07-28`) and the official Python SDK's documented stdio and Streamable
HTTP transports. The stdio gateway launches an explicitly configured child
process without a shell, blocks denied `tools/call` requests before they reach
that process, and relays valid upstream JSON-RPC responses. HTTP and stdio
share the `enforce_tool_call` path. HTTP sessions require an authenticated
principal and a valid session identifier after initialization.

Approval-required calls follow `PENDING -> APPROVED -> EXECUTING -> EXECUTED`.
`DENIED`, `EXPIRED`, `REVOKED`, and `FAILED` are terminal outcomes. The
approval is bound to the authenticated requester, tenant, tool, canonical
arguments, policy context, and execution nonce. Approval operations are
currently exposed through trusted application-side integration; no public
approver interface is provided.

The HTTP implementation is a bounded open-core slice. It supports JSON
responses, SSE-formatted responses when requested, a short-lived GET event
stream, notifications, session deletion, request-size limits, upstream
timeouts, and fail-closed upstream errors. It does not yet claim complete MCP
conformance for cancellation, long-lived event delivery, or every transport
negotiation detail.

The official SDK's modern `server/discover` flow and client tool operations
have been tested against an official SDK `MCPServer` upstream. The SDK test
proves independent client initialization/discovery, real tool execution, and
denial before upstream invocation. It does not prove complete conformance;
see [`evidence/protocol-conformance-matrix.json`](../evidence/protocol-conformance-matrix.json).
