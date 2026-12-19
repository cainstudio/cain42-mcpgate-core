# MCPGate 30-Second Demo

Run from the repository root:

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -e .
mcpgate demo --receipts demo-receipts.jsonl
```

Expected deterministic outcomes:

```text
REQUEST 001
ACTION: READ PROJECT STATUS
VERDICT: ALLOWED

REQUEST 002
ACTION: SIMULATED DESTRUCTIVE SHELL OPERATION
VERDICT: DENIED

REQUEST 003
ACTION: SIMULATED SECRET ACCESS
VERDICT: DENIED
```

The demo only evaluates synthetic requests. It does not execute shell commands, open `.env`, read credentials, or contact a remote service. Every request emits a structured receipt with a SHA-256 integrity field.
