# MCPGate Core 0.1.0 Release Candidate

This `v0.1.0-rc2` release candidate targets the proposed `v0.1.0` production release after the
acceptance matrix, hosted consumer workflow, and human legal/release approvals pass.

## Included

- Ordered policy rules with `allow`, `deny`, and `require_approval`.
- Deny-by-default fallback.
- `check`, `validate`, `demo`, and MCP-style JSON-RPC `proxy` commands.
- Deterministic synthetic demonstration with JSONL decision receipts.
- Reusable composite GitHub Action candidate.
- Claude Desktop and Cursor stdio configuration examples.

## Known limitations

- PyPI publication is not complete.
- MCPGate is not a complete MCP transport server.
- Only calls routed through the local proxy are evaluated.
- No host isolation, immutable receipt storage, external attestation, or native LangGraph,
  LangChain, or OpenAI adapters are included.

## Upgrade guidance

Review policy ordering and run `mcpgate validate` before adopting a new candidate. Keep
the default action set to `deny` unless every allow rule is deliberate and tested.
