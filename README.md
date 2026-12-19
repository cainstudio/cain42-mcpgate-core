# MCPGate

**A deny-by-default policy gate for AI agent tool calls.**

Control what your agent can execute. Inspect every decision. Keep an evidence trail.

**AGENT PROPOSES → MCPGATE EVALUATES → POLICY DECIDES → SYSTEM EXECUTES → RECEIPT RECORDS**

![MCPGate decision flow](assets/mcpgate-architecture.svg)
![MCPGate 20-second demo](assets/mcpgate-demo.gif)

## One-minute quickstart

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install git+https://github.com/cainstudio/cain42-mcpgate-core.git@v0.1.0
mcpgate demo --receipts demo-receipts.jsonl
```

GitHub Releases are the official public distribution channel. The latest verified release
is [`v0.1.0`](https://github.com/cainstudio/cain42-mcpgate-core/releases/tag/v0.1.0).
Alternatively, download the wheel from that release and install it with
`python3 -m pip install ./cain42_mcpgate_core-0.1.0-py3-none-any.whl`.
Supported Python versions are 3.10–3.14.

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

## GitHub Actions

External repositories can consume the reusable composite action:

```yaml
- uses: cainstudio/cain42-mcpgate-core@main
  with:
    policy: policies/examples/default-deny.json
    request: '{"tool":"read_file","args":{"path":"/workspace/README.md"}}'
    receipts: artifacts/mcpgate-receipts.jsonl
```

The action validates the policy, optionally evaluates one request, writes a receipt,
publishes only decision metadata to the job summary, and fails closed on evaluation
errors or `deny`/`require_approval`. See [`action.yml`](action.yml) and
[`docs/github-action.md`](docs/github-action.md). Pin a reviewed commit in consumer
workflows rather than tracking `main`.

## MCP-style proxy

```bash
cat examples/messages.jsonl | mcpgate proxy \
  --policy policies/examples/default-deny.json \
  --receipts decisions.jsonl
```

This is a minimal newline-delimited JSON-RPC filter for `tools/call` messages, not a complete MCP server or transport implementation. Only calls routed through this proxy are evaluated.

## Integrations

Copyable stdio configuration examples are provided for Claude Desktop and Cursor in [`examples/`](examples/). LangGraph, LangChain, and OpenAI SDK adapters are not implemented in this release.

## Decision receipts

Receipts include the request, actor/context fields when supplied, policy decision, matched rule, timestamp, request SHA-256, and receipt SHA-256. Local JSONL is auditable but is not immutable storage or external attestation.

## Security limits

MCPGate does not protect a tool server that bypasses the proxy, a compromised host/runtime, prompt injection outside the intercepted boundary, or data leakage through an allowed operation. Read [`docs/threat-model.md`](docs/threat-model.md) before production use.

## GitHub Actions

The candidate workflow at [`.github/workflows/mcpgate-policy.yml`](.github/workflows/mcpgate-policy.yml) validates the policy, runs the synthetic demo, uploads receipts, and requests only `contents: read`. It does not execute agent actions or modify pull requests.

## Status and license

This is an open-core preview release distributed through GitHub Releases, not PyPI. The
repository license is Apache-2.0; commercial hosted control planes, enterprise RBAC/SSO,
managed approvals, fleet telemetry, managed keys, and hosted evidence exports are outside
this repository.

## Documentation

- [Quickstart](docs/quickstart.md)
- [Installation](MCPGATE_INSTALLATION.md)
- [Demo](MCPGATE_DEMO.md)
- [Integrations](MCPGATE_INTEGRATIONS.md)
- [Architecture](docs/architecture.md)
- [Receipts](docs/receipts.md)
- [GitHub Action](docs/github-action.md)
- [Threat model](MCPGATE_THREAT_MODEL.md)
- [Limitations](docs/limitations.md)
- [Troubleshooting](docs/troubleshooting.md)
- [Release process](docs/release-process.md)
- [Provenance](PROVENANCE.md)
- [Third-party notices](THIRD_PARTY_NOTICES.md)
- [Release security review](RELEASE_SECURITY_REVIEW.md)
- [Policy specification](docs/policy-spec.md)
- [Contributing](CONTRIBUTING.md)
- [Security](SECURITY.md)
