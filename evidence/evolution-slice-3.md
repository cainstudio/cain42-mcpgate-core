# Evolution slice 3 evidence

## SDK

- Package: `mcp`
- Version: `2.4.0`
- Python requirement from the official package: Python 3.11+
- Tested environment: Python 3.14 on Linux
- MCP versions exercised by the gateway: `2025-03-26`, `2025-06-18`,
  `2025-11-25`, and `2026-07-28`

The dependency is optional under the `mcp` extra so the existing core package
can continue to install on Python 3.10. SDK interoperability tests require
Python 3.11+ and install `cain42-mcpgate-core[mcp]`.

## Real interoperability

The official SDK client connected to the gateway over Streamable HTTP and
stdio. The upstream process was an independently implemented official SDK
`MCPServer` exposing `add` and `forbidden` tools. The client discovered both
tools and received the real result `5` from `add(2, 3)`.

The policy allowed `add` and denied `forbidden`. The upstream invocation log
contained only:

```json
{"tool": "add", "arguments": {"a": 2, "b": 3}}
```

The denied call returned an SDK `MCPError` and produced no upstream invocation.

## Commands

```text
PYTHONPATH=src .venv-sdk/bin/pytest -q tests/test_sdk_interop.py
PYTHONPATH=src pytest -q
```

Results:

- Official SDK interoperability: **3 passed**
- Existing and new repository suite with SDK installed: **41 passed**
- Core-only suite without the optional SDK: **38 passed, 1 skipped**

## Limitations

The SDK's current client uses the modern `server/discover` flow. MCPGate
supports the modern client through a stateless request path and translates
legacy upstream result envelopes to the modern result metadata. Long-lived
server events, cancellation propagation, OAuth/OIDC, and complete protocol
conformance remain incomplete.
