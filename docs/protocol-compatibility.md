# MCP protocol compatibility

MCPGate Core's evolution branch includes a narrow stdio mediation boundary, but
is **not** yet a complete MCP client, server, or transport implementation.

| Area | Status | Evidence |
|---|---|---|
| Newline-delimited JSON input | Implemented and tested | `mcpgate proxy`, `tests/test_cli.py` |
| JSON-RPC 2.0 request validation | Implemented and tested | `src/mcpgate/cli.py`, `tests/test_cli.py` |
| `tools/call` policy filtering | Implemented and tested | `src/mcpgate/cli.py`, `tests/test_cli.py` |
| stdio process launching and downstream routing | Implemented for newline JSON-RPC mediation | `src/mcpgate/gateway.py`, `tests/test_gateway.py` |
| Streamable HTTP | Not implemented | No HTTP server/client |
| MCP initialization/version negotiation | Pass-through only; not negotiated by the gateway | No MCP SDK dependency |
| Tool discovery and schema validation | Not implemented | Only call-message filtering |
| Resources and prompts | Not implemented | No handlers |
| Progress, cancellation, elicitation | Not implemented | No session transport |
| OAuth/OIDC MCP authorization | Not implemented | Identity primitives are local only |

The implementation was compared against the official MCP specification
(`2026-07-28`) and the official Python SDK's documented stdio and Streamable
HTTP transports. The stdio gateway launches an explicitly configured child
process without a shell, blocks denied `tools/call` requests before they reach
that process, and relays valid upstream JSON-RPC responses. It does not yet
implement MCP session negotiation, discovery, cancellation, or Streamable HTTP,
so full MCP compatibility is not claimed.
