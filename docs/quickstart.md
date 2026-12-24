# Quickstart

MCPGate can be installed from a stable GitHub Release, the published
prerelease, or the development branch. The evolution branch is not a stable
release.

## Stable release

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install \
  https://github.com/cainstudio/cain42-mcpgate-core/releases/download/v0.1.0/cain42_mcpgate_core-0.1.0-py3-none-any.whl
mcpgate demo --receipts demo-receipts.jsonl
```

## Development checkout

```bash
git clone https://github.com/cainstudio/cain42-mcpgate-core.git
cd cain42-mcpgate-core
git switch evolution/mcp-gateway
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e .
```

For official MCP SDK interoperability tests:

```bash
python -m pip install -e '.[mcp]'
pip install pytest "mcp==2.4.0" "cryptography>=42" "PyYAML>=6"   # without them the SDK tests are skipped and the run fails
PYTHONPATH=src pytest -q
```

## Evaluate a request

```bash
mcpgate check \
  --policy policies/examples/default-deny.json \
  --tool read_file \
  --args '{"path":"/workspace/README.md"}' \
  --receipts decisions.jsonl
```

Exit codes are `0` for allow, `2` for deny, and `3` for approval required.
The synthetic demo does not execute shell commands or read secret files.

## Run a gateway

```bash
mcpgate gateway \
  --policy policies/examples/default-deny.json \
  --receipts decisions.jsonl \
  -- python3 ./your-upstream-server.py
```

For HTTP, configure the local development bearer adapter:

```bash
mcpgate http \
  --policy policies/examples/default-deny.json \
  --bearer-token change-me \
  --subject local-user \
  --tenant default \
  --port 8000 \
  -- python3 ./your-upstream-server.py
```

This adapter is not OAuth/OIDC. See
[authorization](authorization.md), [protocol compatibility](protocol-compatibility.md),
and [limitations](limitations.md) for the actual security boundary.
The listener is limited to loopback binds because it does not provide TLS. Use
a TLS-terminating reverse proxy for remote clients.
