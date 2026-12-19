# Evolution slice 2 evidence

## Implemented

- `src/mcpgate/http_gateway.py` provides a bounded Streamable HTTP endpoint at
  `/mcp`.
- Initialization creates a session, validates supported protocol versions,
  starts a real upstream subprocess, and relays the upstream response.
- `tools/list`, notifications, and `tools/call` use the session's upstream
  process.
- `tools/call` enforcement is shared by stdio and HTTP through
  `src/mcpgate/enforcement.py`.
- Denied HTTP calls return a JSON-RPC error and are not written to upstream
  stdin.
- `src/mcpgate/identity.py` provides an explicit authentication interface and a
  constant-time static bearer adapter for local tests. OAuth/OIDC is not
  implemented.
- SQLite approvals now support restart recovery, revocation, single-use
  consumption, and optional policy-context binding.

## Verification

Command:

```text
PYTHONPATH=src pytest -q
```

Result: **38 passed** on Linux with the repository Python environment.

The HTTP integration test uses a real subprocess MCP-style JSON-RPC server
fixture. It verifies unauthenticated rejection, initialization, session
validation, tool discovery, allowed execution, denied execution, and session
deletion. It also verifies that the upstream observed only the allowed tool.

## Deliberate limitations

This slice does not claim full MCP conformance, OAuth/OIDC, cancellation,
durable server-to-client event delivery, multi-node session storage, network
upstream connectors, or production readiness.
