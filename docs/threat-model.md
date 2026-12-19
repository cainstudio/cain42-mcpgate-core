# Threat Model (v0.1)

## What MCPGate Core helps with
- **Overbroad tool access:** deny-by-default policies limit which tools an agent can call.
- **Dangerous arguments:** rules can block risky argument patterns (e.g. `rm -rf`, `.env` access).
- **Missing approvals:** risky actions can be marked `require_approval`.
- **Audit gaps:** decisions can be logged as JSONL receipts.

## What it does NOT protect against
- A malicious or compromised host that bypasses the gate.
- Tool servers that ignore policy and execute actions directly.
- Prompt injection by itself (it only controls tool calls it sees).
- Data leakage through allowed tools/args.
- Identity/authentication of agents (actor is caller-provided unless integrated with a trusted identity layer).
- Tamper-proof storage (local JSONL is auditable but not immutable unless you add signing/anchoring).

## Safe use guidance
- Default to `deny`.
- Allowlist specific tools and argument scopes.
- Require approval for writes, network egress, payments, deploys, and destructive actions.
- Log receipts and monitor denials.
- Test policies against real tool-call traces before production.
