# MCPGate Core v0.5.0

Breaking: every approval needs the approver's own Ed25519 signature. The old mode, in which the gateway could sign, is gone (MG-17). Fixed and tested by CAIN. Nobody outside CAIN has retested it yet.

---

# MCPGate Core v0.4.0

Security release with two breaking changes: approval stores need `approver_keys`, and the strictest matching rule wins. See `CHANGELOG.md`. Fixed and tested by CAIN. Nobody outside CAIN has retested it yet.

---

# MCPGate Core v0.3.0

Security release. `v0.1.0`, `v0.2.0-rc1` and `v0.2.0` can be bypassed: a denied tool call reached the upstream when its method was written as `Tools/Call`, and `resources/read` was never checked. Upgrade, then run `mcpgate validate` on your policy, because methods that were forwarded unchecked are now denied until a rule allows them. The full list is in `CHANGELOG.md`.

The fixes were tested by CAIN. Nobody outside CAIN has checked them.

---

# MCPGate Core v0.1.0

This production release follows `v0.1.0-rc1` and `v0.1.0-rc2`. The acceptance matrix,
hosted consumer workflow, artifact review, and owner release approval are complete.
Formal legal review remains a separate legal-process record, not a claim made by this
technical release note.

## Included

- Ordered policy rules with `allow`, `deny`, and `require_approval`.
- Deny-by-default fallback.
- `check`, `validate`, `demo`, and MCP-style JSON-RPC `proxy` commands.
- Deterministic synthetic demonstration with JSONL decision receipts.
- Reusable composite GitHub Action candidate.
- Claude Desktop and Cursor stdio configuration examples.

## Known limitations

- GitHub Releases are the official distribution channel; PyPI publication is not used.
- MCPGate is not a complete MCP transport server.
- Only calls routed through the local proxy are evaluated.
- No host isolation, immutable receipt storage, external attestation, or native LangGraph,
  LangChain, or OpenAI adapters are included.

## Upgrade guidance

Review policy ordering and run `mcpgate validate` before adopting a new candidate. Keep
the default action set to `deny` unless every allow rule is deliberate and tested.

## Distribution

Install from the tagged source:

```bash
python3 -m pip install git+https://github.com/cainstudio/cain42-mcpgate-core.git@v0.1.0
```

Or download the wheel and verify it against the release `SHA256SUMS.txt` before installing.
