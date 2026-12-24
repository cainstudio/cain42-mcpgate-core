# CAIN-42 MCPGate Core

## Open-Core MCP Execution Gateway

MCPGate Core is a deny-by-default execution gateway for AI agents and MCP
tools. It evaluates tool requests, blocks unauthorized calls before they reach
an upstream process, optionally requires a tenant-bound approval, and records
verifiable decision and execution receipts.

**NO AUTHORIZATION -> NO EXECUTION**

```text
AGENT -> MCPGATE -> POLICY -> APPROVAL (WHEN REQUIRED) -> UPSTREAM TOOL -> RECEIPT
```

This repository is an open-core development product. It is not a claim of
production readiness, full MCP conformance, OAuth/OIDC support, or completion
of an independent security audit.

## Verified capabilities

| Capability | Evidence |
| --- | --- |
| Shell-free stdio gateway | [`src/mcpgate/gateway.py`](src/mcpgate/gateway.py), [`tests/test_gateway.py`](tests/test_gateway.py) |
| Streamable HTTP gateway | [`src/mcpgate/http_gateway.py`](src/mcpgate/http_gateway.py), [`tests/test_http_gateway.py`](tests/test_http_gateway.py) |
| Official MCP SDK interoperability | [`tests/test_sdk_interop.py`](tests/test_sdk_interop.py), [`evidence/evolution-slice-3.md`](evidence/evolution-slice-3.md) |
| Default-deny policy evaluation | [`src/mcpgate/engine.py`](src/mcpgate/engine.py), [`src/mcpgate/policy.py`](src/mcpgate/policy.py) |
| Allow, deny, and require-approval decisions | [`src/mcpgate/policy.py`](src/mcpgate/policy.py) |
| Tenant-bound approval lifecycle | [`src/mcpgate/approval.py`](src/mcpgate/approval.py), [`tests/test_approval_gateway.py`](tests/test_approval_gateway.py) |
| Exact-argument and policy-context binding | [`src/mcpgate/approval.py`](src/mcpgate/approval.py) |
| Single-use, expiration, revocation, and replay protection | [`tests/test_approval_gateway.py`](tests/test_approval_gateway.py) |
| SQLite restart recovery | [`tests/test_access_approval.py`](tests/test_access_approval.py) |
| Decision and execution receipts | [`src/mcpgate/engine.py`](src/mcpgate/engine.py), [`docs/receipts.md`](docs/receipts.md) |
| Offline receipt verification | [`src/mcpgate/verify.py`](src/mcpgate/verify.py), [`tests/test_verify.py`](tests/test_verify.py) |

The current verified evolution milestone is
[`813025b`](https://github.com/cainstudio/cain42-mcpgate-core/commit/813025b854214319d9a930fe477593019e5256ef).

## Installation

> **Security notice, 24 December 2026.** Releases `v0.1.0`, `v0.2.0-rc1` and `v0.2.0`, and version 0.3.0 from source, have known bypasses (see [CHANGELOG.md](CHANGELOG.md)). Do not use them as a security control. The fixes are in the source on `main`, version 0.5.0. Grokbot tested version 0.4.0 in December 2026; 0.5.0 was tested by CAIN only.

### Stable release

The stable public distribution channel is GitHub Releases. The latest stable
release is [`v0.1.0`](https://github.com/cainstudio/cain42-mcpgate-core/releases/tag/v0.1.0):

```bash
python3 -m pip install \
  https://github.com/cainstudio/cain42-mcpgate-core/releases/download/v0.1.0/cain42_mcpgate_core-0.1.0-py3-none-any.whl
```

### Current prerelease

`v0.2.0-rc1` is a published prerelease and must not be treated as stable:

```bash
python3 -m pip install \
  https://github.com/cainstudio/cain42-mcpgate-core/releases/download/v0.2.0-rc1/cain42_mcpgate_core-0.2.0rc1-py3-none-any.whl
```

### Development branch

Use this only for the current evolution implementation:

```bash
python3 -m pip install \
  git+https://github.com/cainstudio/cain42-mcpgate-core.git@evolution/mcp-gateway
```

The optional official SDK test dependency is pinned to `mcp==2.4.0` and
requires Python 3.11 or newer:

```bash
python3 -m pip install -e '.[mcp]'
```

The package itself supports Python 3.10+.

## Quickstart

```bash
mcpgate demo --receipts demo-receipts.jsonl
mcpgate check \
  --policy policies/examples/default-deny.json \
  --tool read_file \
  --args '{"path":"/workspace/README.md"}'
```

Exit codes are `0=allow`, `2=deny`, and `3=require_approval`.
See [`docs/quickstart.md`](docs/quickstart.md) and
[`docs/policy-spec.md`](docs/policy-spec.md).

## Gateway operation

### Stdio

```bash
mcpgate gateway \
  --policy policies/examples/default-deny.json \
  --receipts decisions.jsonl \
  -- python3 ./your-upstream-server.py
```

The gateway forwards non-tool JSON-RPC traffic, forwards allowed tool calls,
and rejects denied or pending approval-required calls before upstream
invocation. It never invokes a shell.

### Streamable HTTP

```bash
mcpgate http \
  --policy policies/examples/default-deny.json \
  --bearer-token change-me \
  --subject local-user \
  --tenant default \
  --port 8000 \
  -- python3 ./your-upstream-server.py
```

This local static bearer adapter is a trusted development boundary, not
OAuth/OIDC or a production identity provider. HTTP clients initialize at
`/mcp`, receive a session identifier for supported protocol versions, and must
present authenticated credentials and the correct session thereafter.
The listener refuses non-loopback binds because this development adapter does
not provide TLS; expose it remotely only through a TLS-terminating reverse
proxy.

## Security limitations

- No OAuth 2.1, OpenID Connect, JWT validation, or JWKS rotation.
- No public approver HTTP control plane; approval administration currently
  requires trusted application-side integration.
- SQLite approval persistence is single-node, not a shared production database.
- MCP resources, prompts, elicitation, complete event semantics, and full
  protocol conformance are not implemented.
- Cancellation propagation and long-lived event resumption are incomplete.
- No Docker/Kubernetes production deployment qualification.
- No independent third-party security audit.
- SHA-256 receipts detect tampering but are not digital signatures or
  independent execution attestations.
  Approvals do carry the approver's own Ed25519 signature.

Read [`docs/limitations.md`](docs/limitations.md) and
[`docs/threat-model.md`](docs/threat-model.md) before deployment.

## Evidence and documentation

- [Source-of-truth report](evidence/source-of-truth.md)
- [Evolution Slice 2 evidence](evidence/evolution-slice-2.md)
- [Evolution Slice 3 evidence](evidence/evolution-slice-3.md)
- [Evolution Slice 4 evidence](evidence/evolution-slice-4.md)
- [Capability inventory](evidence/capability-inventory.json)
- [Protocol conformance matrix](evidence/protocol-conformance-matrix.json)
- [Architecture](docs/architecture.md)
- [Authorization and approvals](docs/authorization.md)
- [Protocol compatibility](docs/protocol-compatibility.md)
- [Distribution](docs/distribution.md)
- [Receipt verification](docs/receipts.md)

## Validation

```bash
pip install pytest "mcp==2.4.0" "cryptography>=42" "PyYAML>=6"
./verify.sh --expect-commit <sha you got from outside this repository>
# file hashes, commit and all 120 tests; a skipped or missing test is a failure
```

## Status and license

`v0.1.0` and `v0.2.0-rc1` remain unchanged. The evolution branch is not a
stable release. Anaconda.org and Cloudsmith workflows are prepared but no
public publication is verified. The project is Apache-2.0 licensed.
