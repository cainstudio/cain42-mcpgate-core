# Quickstart

MCPGate can be used from a built wheel, a future approved package release, or a
development checkout.

## Local wheel

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install build
python3 -m build --wheel
python3 -m pip install dist/*.whl
mcpgate demo --receipts demo-receipts.jsonl
```

The demo evaluates synthetic requests only; it does not execute shell commands or read
secret files.

## Evaluate a request

```bash
mcpgate check \
  --policy policies/examples/default-deny.json \
  --tool read_file \
  --args '{"path":"/workspace/README.md"}' \
  --receipts decisions.jsonl
```

Exit codes are `0` for allow, `2` for deny, and `3` for approval required.
