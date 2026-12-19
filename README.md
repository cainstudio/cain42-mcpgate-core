# MCPGate

**A deny-by-default policy gate for AI agent tool calls.**

Control what your agent can execute. Inspect every decision. Keep an evidence trail.

## Latest Development: v0.2.0-rc1

The current development implementation adds trusted RBAC/ABAC primitives,
tenant-bound approvals with exact-argument binding and single-use replay
protection, an offline receipt verifier, fail-closed JSON-RPC validation,
Conda packaging, gated Anaconda.org/Cloudsmith publication workflows, and an
initial stdio execution gateway that blocks denied calls before an explicitly
configured upstream process. The evolution branch also includes a bounded
Streamable HTTP gateway with authenticated session ingress. Local validation
currently covers 38 tests and a policy-evaluation benchmark;
see [`evidence/v0.2.0-rc1/`](evidence/v0.2.0-rc1/) for reproducible evidence.

These primitives are not equivalent to a fully integrated production execution
gateway. The implementation does not yet provide complete MCP Streamable HTTP
transport, MCP initialization/version negotiation, tool discovery/schema
routing, OAuth 2.1/OIDC, JWT/JWKS validation, durable multi-node approvals,
native framework adapters, a connector ecosystem, telemetry exporters,
production Docker/Kubernetes deployment, or complete downstream execution
routing.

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
Supported Python versions are 3.10–3.14. Anaconda.org and Cloudsmith
publication are prepared but are not verified until an authorized maintainer
configures the destinations and completes clean-environment installation
tests; see [`docs/distribution.md`](docs/distribution.md).

Official MCP SDK interoperability tests use the pinned `mcp==2.4.0` optional
extra on Python 3.11+:

```bash
python3 -m pip install -e '.[mcp]'
PYTHONPATH=src pytest -q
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

## Stdio gateway (evolution branch)

The evolution branch can mediate a real newline-delimited JSON-RPC upstream
process without invoking a shell:

```bash
mcpgate gateway \
  --policy policies/examples/default-deny.json \
  --receipts decisions.jsonl \
  -- python3 ./your-upstream-server.py
```

Non-tool messages are forwarded, allowed `tools/call` requests are forwarded
to the child process, and denied or approval-required calls are rejected before
execution. This is an initial stdio boundary, not full MCP transport support;
see [`docs/protocol-compatibility.md`](docs/protocol-compatibility.md).

## Streamable HTTP gateway (evolution branch)

Run the HTTP gateway with a development bearer token:

```bash
mcpgate http \
  --policy policies/examples/default-deny.json \
  --bearer-token change-me \
  --subject local-user \
  --tenant default \
  --port 8000 \
  -- python3 ./your-upstream-server.py
```

Clients use `POST /mcp` to initialize and receive an `Mcp-Session-Id`; later
requests must present that session ID and the bearer credential. This local
token adapter is not OAuth/OIDC and is not a production identity provider.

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
- [Distribution](docs/distribution.md)
- [Provenance](PROVENANCE.md)
- [Third-party notices](THIRD_PARTY_NOTICES.md)
- [Release security review](RELEASE_SECURITY_REVIEW.md)
- [Policy specification](docs/policy-spec.md)
- [Authorization and approvals](docs/authorization.md)
- [MCP protocol compatibility](docs/protocol-compatibility.md)
- [Contributing](CONTRIBUTING.md)
- [Security](SECURITY.md)
