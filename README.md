# CAIN-42 MCPGate Core (Open Core)

**Default-deny policy enforcement for AI agent tool calls.**

MCPGate Core is a small, local-first gate that sits in front of agent/MCP tool calls and answers one question before execution:

> **Is this tool call allowed?**

It evaluates each call against a policy and returns `allow`, `deny`, or `require_approval` — with a machine-readable decision receipt you can log and audit.

This is **Open Core #1** in the CAIN-42 open-core series by FIRME AI CORPORATION.

## Why this exists

AI agents can call real tools (shell, files, GitHub, Slack, databases, payments). Most setups still allow too much by default. MCPGate Core gives you a simple, testable **deny-by-default** boundary:

- block dangerous tool calls before they run
- require human approval for risky actions
- keep a local audit trail of decisions
- version-control your agent permissions as policy files

## 60-second quickstart

```bash
git clone https://github.com/cainstudio/cain42-mcpgate-core.git
cd cain42-mcpgate-core
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
```

Evaluate a tool call:

```bash
mcpgate check \
  --policy policies/examples/default-deny.json \
  --tool read_file \
  --args '{"path":"/workspace/README.md"}'
```

Output (example):

```json
{
  "decision": "allow",
  "tool": "read_file",
  "rule_id": "allow-read-workspace",
  "reason": "Reading files inside /workspace is allowed",
  "policy_name": "default-deny",
  "policy_source": "policies/examples/default-deny.json",
  "timestamp": "2026-12-19T00:00:00+00:00",
  "request_sha256": "..."
}
```

Deny a dangerous call:

```bash
mcpgate check \
  --policy policies/examples/default-deny.json \
  --tool shell \
  --args '{"command":"rm -rf /"}'
```

Exit codes: `0=allow`, `2=deny`, `3=require_approval`.

## Policy format (v1)

Policies are JSON (YAML also supported with `pip install cain42-mcpgate-core[yaml]`).

```json
{
  "version": "1",
  "name": "default-deny",
  "default": "deny",
  "rules": [
    {
      "id": "allow-read-workspace",
      "tool": "read_file",
      "action": "allow",
      "when": { "args.path": { "starts_with": "/workspace/" } },
      "reason": "Reading files inside /workspace is allowed"
    },
    {
      "id": "deny-shell",
      "tool": "shell*",
      "action": "deny",
      "reason": "Shell execution is denied by default"
    }
  ]
}
```

### Rule matching
- Rules are evaluated **top to bottom**; first match wins.
- `tool` supports glob patterns (`*`, `git_*`, etc.).
- `when` matches dotted fields like `args.path`, `args.command`.
- Supported condition operators: `equals`, `not_equals`, `in`, `not_in`, `starts_with`, `ends_with`, `contains`, `matches` (glob), `exists`.
- If no rule matches, `default` is used (`deny` recommended).

See [`docs/policy-spec.md`](docs/policy-spec.md).

## Stdio JSON-RPC proxy filter (MCP-style)

MCPGate Core can filter newline-delimited JSON-RPC messages from stdin. `tools/call` requests are evaluated; denied calls return a JSON-RPC error (and are not forwarded).

```bash
cat messages.jsonl | mcpgate proxy --policy policies/examples/default-deny.json
```

Example blocked response:

```json
{"jsonrpc":"2.0","id":1,"error":{"code":-32001,"message":"MCPGate deny: Shell execution is denied by default","data":{...decision...}}}
```

This is a minimal local filter (not a full MCP transport). Use it as a building block in your agent/tooling pipeline.

## Decision receipts

Add `--receipts decisions.jsonl` to append JSONL audit records:

```bash
mcpgate check --policy policies/examples/default-deny.json --tool http_request --args '{"url":"https://example.com"}' --receipts decisions.jsonl --full
```

Each receipt includes the decision, original request, timestamp, request hash, and receipt hash.

## What’s in this repo

- `src/mcpgate/` — policy engine, evaluator, CLI
- `policies/examples/` — safe default policies
- `docs/policy-spec.md` — policy schema/spec
- `docs/threat-model.md` — what this protects / does not protect
- `tests/` — automated tests

## Open core boundary

**Open (this repo):** local policy engine, CLI, JSON-RPC filter, policy schema, examples, receipts format.  
**Commercial/hosted (separate):** managed control plane, org RBAC/SSO, approval workflows UI, fleet telemetry, managed signing/keys, hosted evidence/compliance exports.

## Status & safety

- Status: **v0.1.0 open-core preview**
- This is a security control aid, not a guarantee of safety.
- Default to `deny`. Test policies before production use.
- No AGI claims. No third-party certification claimed.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Security issues: see [SECURITY.md](SECURITY.md).

## License

Apache-2.0 © 2026 FIRME AI CORPORATION. See [LICENSE](LICENSE).
