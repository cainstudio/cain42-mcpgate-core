# Decision receipts

Each evaluated request can append one JSON object per line to a receipts file. A receipt
contains the request, decision, matched rule, policy source, timestamp, request SHA-256,
and receipt SHA-256.

Receipts are useful local evidence, not immutable storage or external attestation.
Protect receipt files according to the sensitivity of tool arguments.

```bash
mcpgate check --policy policies/examples/default-deny.json \
  --tool read_file --args '{"path":"/workspace/README.md"}' \
  --receipts decisions.jsonl --full
```
