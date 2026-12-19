# MCPGate Threat Model

## Protected path

Agent/tool requests traverse a local policy evaluator before the configured proxy forwards allowed JSON-RPC messages. Denied and approval-required requests are not forwarded by the proxy.

## Helps with

- Default-deny tool permissions.
- Argument-scoped file and command rules.
- Human approval states.
- Local decision receipts.
- Policy regression checks in CI.

## Does not help with

- A tool server that bypasses the proxy.
- A compromised host or Python runtime.
- Prompt injection outside the intercepted tool boundary.
- Identity authentication when `actor` is caller-supplied.
- Leakage through an allowed operation.
- Immutable or externally witnessed receipt storage.

The MCP authorization specification separately defines transport-level OAuth requirements for restricted HTTP servers; MCPGate's local policy gate is not a replacement for that authorization layer.
