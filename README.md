# MCPGate

**A deny-by-default policy gate for AI agent tool calls.**

Control what your agent can execute. Inspect every decision. Keep an evidence trail.

![MCPGate decision flow](assets/mcpgate-architecture.svg)

## 30-second quickstart

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -e .
mcpgate demo --receipts demo-receipts.jsonl
```

The demo evaluates three synthetic requests:

```text
REQUEST 001  READ PROJECT STATUS
VERDICT: ALLOWED

REQUEST 002  SIMULATED DESTRUCTIVE SHELL OPERATION
VERDICT: DENIED

REQUEST 003  SIMULATED SECRET ACCESS
VERDICT: DENIED
```

No destructive command runs and no secret file is opened. Each decision writes a JSONL receipt.

## What MCPGate does

MCPGate evaluates a tool name and structured arguments against an ordered policy before the configured proxy forwards the request. It returns `allow`, `deny`, or `require_approval`, with a rule ID and reason. If no rule matches, the policy default applies; `deny` is recommended.

```bash
mcpgate check \
  --policy policies/examples/default-deny.json \
  --tool read_file \
  --args '{"path":"/workspace/README.md"}'
```

Exit codes are `0=allow`, `2=deny`, and `3=require_approval`.

## Policy validation

```bash
mcpgate validate --policy policies/examples/default-deny.json
```

Policies use ordered rules with glob tool names and argument conditions. See [`docs/policy-spec.md`](docs/policy-spec.md).

## MCP-style proxy

```bash
cat examples/messages.jsonl | mcpgate proxy \
  --policy policies/examples/default-deny.json \
  --receipts decisions.jsonl
```

This is a minimal newline-delimited JSON-RPC filter for `tools/call` messages, not a complete MCP server or transport implementation. Only calls routed through this proxy are evaluated.

## Integrations

Copyable stdio configuration examples are provided for Claude Desktop and Cursor in [`examples/`](examples/). LangGraph, LangChain, and OpenAI SDK adapters are not implemented in this release candidate.

## Decision receipts

Receipts include the request, actor/context fields when supplied, policy decision, matched rule, timestamp, request SHA-256, and receipt SHA-256. Local JSONL is auditable but is not immutable storage or external attestation.

## Security limits

MCPGate does not protect a tool server that bypasses the proxy, a compromised host/runtime, prompt injection outside the intercepted boundary, or data leakage through an allowed operation. Read [`docs/threat-model.md`](docs/threat-model.md) before production use.

## GitHub Actions

The candidate workflow at [`.github/workflows/mcpgate-policy.yml`](.github/workflows/mcpgate-policy.yml) validates the policy, runs the synthetic demo, uploads receipts, and requests only `contents: read`. It does not execute agent actions or modify pull requests.

## Status and license

This is an open-core preview release candidate. The local candidate is not published to PyPI. The repository license is Apache-2.0; commercial hosted control planes, enterprise RBAC/SSO, managed approvals, fleet telemetry, managed keys, and hosted evidence exports are outside this repository.

## Documentation

- [Installation](MCPGATE_INSTALLATION.md)
- [Demo](MCPGATE_DEMO.md)
- [Integrations](MCPGATE_INTEGRATIONS.md)
- [Threat model](MCPGATE_THREAT_MODEL.md)
- [Policy specification](docs/policy-spec.md)
- [Contributing](CONTRIBUTING.md)
- [Security](SECURITY.md)
