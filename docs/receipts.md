# Decision receipts

Each evaluated request can append one JSON object per line to a receipts file. A receipt
contains the request, decision, matched rule, policy source, timestamp, request SHA-256,
and receipt SHA-256.

The SHA-256 alone only detects accidental change: anyone can write a receipt with a correct
digest. To prove that a receipt came from your gateway, give the gateway a key:

```bash
(umask 077; python3 -c "import secrets; print(secrets.token_hex(32))" > receipt.key)
export MCPGATE_RECEIPT_KEY_FILE=$PWD/receipt.key
python3 verification/verify_receipts.py decisions.jsonl   # exit 0 only if all are authentic
```

The key is shared: whoever can verify can also forge. Deleting whole lines from the file is
not detected. Without a key, receipts are reported as `unsigned` and do not verify.

Receipts are useful local evidence, not immutable storage or external attestation.
Protect receipt files according to the sensitivity of tool arguments.

```bash
mcpgate check --policy policies/examples/default-deny.json \
  --tool read_file --args '{"path":"/workspace/README.md"}' \
  --receipts decisions.jsonl --full
```
