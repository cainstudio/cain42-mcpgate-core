# Architecture

MCPGate has four public layers:

1. A JSON or optional YAML policy parser.
2. An ordered first-match decision engine.
3. A local newline-delimited JSON-RPC filter for `tools/call`-style messages.
4. JSONL decision receipts containing request and receipt hashes.

Allowed messages are forwarded unchanged by the proxy. Denied and approval-required
calls receive a JSON-RPC error and are not forwarded. Non-tool messages pass through.

This is a local policy gate, not a complete MCP transport implementation.
