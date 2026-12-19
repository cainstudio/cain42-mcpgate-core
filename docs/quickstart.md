# Quickstart

MCPGate can be used from a GitHub Release wheel, directly from the tagged GitHub source,
or a development checkout.

## Official release installation

```bash
python3 -m pip install git+https://github.com/cainstudio/cain42-mcpgate-core.git@v0.1.0
# Or install the downloaded GitHub Release wheel:
python3 -m pip install ./cain42_mcpgate_core-0.1.0-py3-none-any.whl
```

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
