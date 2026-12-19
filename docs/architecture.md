# Architecture

MCPGate has one shared security boundary and two transport adapters:

1. `policy.py` parses ordered allow, deny, and `require_approval` rules.
2. `engine.py` evaluates a tool request and creates a canonical SHA-256
   decision receipt.
3. `enforcement.py` is the shared `enforce_tool_call` path used by stdio and
   Streamable HTTP.
4. `gateway.py` mediates a shell-free upstream stdio subprocess.
5. `http_gateway.py` provides bounded `/mcp` HTTP sessions and authenticated
   local bearer ingress.
6. `approval.py` provides in-memory and SQLite approval state transitions.
7. `verify.py` verifies receipt hashes offline.

The execution path is:

```text
AGENT -> MCPGATE -> POLICY -> APPROVAL (WHEN REQUIRED) -> UPSTREAM TOOL -> RECEIPT
```

For an approval-required request, MCPGate creates a server-controlled
`PENDING` approval and returns an approval identifier without forwarding the
call. A trusted approver transitions it to `APPROVED`. The retry must match
the original tenant, requester, tool, canonical arguments, policy context, and
execution nonce. SQLite atomically claims the approval as `EXECUTING`; only
then can the upstream tool be invoked. The upstream response closes the
approval as `EXECUTED` or `FAILED`.

Denied, pending, expired, revoked, mismatched, and replayed requests are
rejected before the upstream boundary. Non-tool JSON-RPC traffic is relayed
according to the transport adapter. HTTP sessions additionally require a
trusted authenticated principal and session ownership.

This is a verified open-core execution slice, not a complete MCP server or
production deployment. Resources, prompts, elicitation, cancellation,
long-lived event resumption, OAuth/OIDC, and multi-node approval storage are
outside the current implementation.
