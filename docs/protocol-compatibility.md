# MCP protocol compatibility

MCPGate Core `0.1.x` is **not** a complete MCP client, server, or transport
implementation.

| Area | Status | Evidence |
|---|---|---|
| Newline-delimited JSON input | Implemented and tested | `mcpgate proxy`, `tests/test_cli.py` |
| JSON-RPC 2.0 request validation | Implemented and tested | `src/mcpgate/cli.py`, `tests/test_cli.py` |
| `tools/call` policy filtering | Implemented and tested | `src/mcpgate/cli.py`, `tests/test_cli.py` |
| stdio process launching and downstream routing | Not implemented | No child-process transport boundary |
| Streamable HTTP | Not implemented | No HTTP server/client |
| MCP initialization/version negotiation | Not implemented | No MCP SDK dependency |
| Tool discovery and schema validation | Not implemented | Only call-message filtering |
| Resources and prompts | Not implemented | No handlers |
| Progress, cancellation, elicitation | Not implemented | No session transport |
| OAuth/OIDC MCP authorization | Not implemented | Identity primitives are local only |

The implementation was compared against the official MCP specification
(`2026-07-28`) and the official Python SDK's documented stdio and Streamable
HTTP transports. Those transports are deliberately not claimed as supported
until an actual SDK-backed interoperability test is added.
