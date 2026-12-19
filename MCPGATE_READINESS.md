# MCPGate Readiness

## Verified in the inspected repository and local candidate

- Public repository: `cainstudio/cain42-mcpgate-core`.
- Apache-2.0 metadata and LICENSE present.
- Python package metadata and `mcpgate` entry point present.
- Policy engine supports ordered first-match rules, glob tool names, conditions, and default actions.
- CLI supports `check` and an MCP-style newline-delimited JSON-RPC `proxy`.
- Receipts contain request data, decision data, and SHA-256 fields.
- Upstream tests pass with `PYTHONPATH=src`; local candidate has 12 passing tests after the demo/policy changes.

## Not verified or not implemented

- No PyPI publication or package download history was verified.
- No native Claude, Cursor, LangGraph, LangChain, or OpenAI SDK adapter exists.
- The proxy is not a full MCP transport and does not intercept actions that bypass it.
- Local JSONL receipts are not tamper-proof storage or external attestation.
- The current CI uses mutable action tags; the campaign candidate pins actions.

## Release blockers

Owner approval for the existing Apache-2.0 release boundary, clean-install matrix, dependency/license review, action security review, and package-content inspection through the existing fail-closed publication gate.
