# MCPGate Core Source of Truth

Verified 2026-12-19 from the public Git repository.

## Branches and ancestry

- `main`: `52340f2b3f27c3fd559d33f9b02358739ab6845d`
- `evolution/mcp-gateway`: `9c1d26f` (public product documentation and
  evidence reconciliation; approval implementation remains in `813025b`)
- The evolution branch is a fast-forward descendant of `main`, nine commits
  ahead. The previous implementation milestone is
  `813025b854214319d9a930fe477593019e5256ef`.
- Published tags remain unchanged: `v0.1.0`, `v0.1.0-rc1`, `v0.1.0-rc2`,
  and `v0.2.0-rc1`.

## Implemented product boundary

The evolution branch contains:

- Default-deny policy evaluation for allow, deny, and require-approval actions.
- Shell-free stdio subprocess mediation.
- Bounded Streamable HTTP sessions with authenticated local bearer ingress.
- Shared HTTP/stdio `enforce_tool_call` authorization.
- Official `mcp==2.4.0` client/server interoperability tests.
- SQLite approval lifecycle with exact request binding, atomic single-use claims,
  restart recovery, expiration, revocation, replay protection, and completion
  receipts.
- Canonical JSON SHA-256 receipt hashing and offline tamper detection.

The execution path is:

`AGENT -> MCPGate -> POLICY -> APPROVAL WHEN REQUIRED -> UPSTREAM TOOL -> RECEIPT`

## Evidence

- Core suite: `PYTHONPATH=src pytest -q` — **41 passed, 1 skipped**.
- SDK suite: `PYTHONPATH=src .venv-sdk/bin/pytest -q` — **45 passed**.
- Wheel build succeeded with pip tooling.
- `evidence/evolution-slice-2.md`, `evidence/evolution-slice-3.md`, and
  `evidence/evolution-slice-4.md` preserve milestone evidence.
- `evidence/capability-inventory.json` and
  `evidence/protocol-conformance-matrix.json` classify implementation status.

## Deliberate non-claims

SHA-256 receipts provide canonical tamper detection, not digital signatures or
independent execution attestation. HMAC approval binding authenticates the
approval record to the gateway key; it is not an Ed25519 receipt signature.
JSONL receipts are not an immutable audit service.

OAuth/OIDC, a public approver control plane, shared multi-node approval storage,
full MCP conformance, cancellation propagation, long-lived event resumption,
and production Docker/Kubernetes qualification remain incomplete.

