from __future__ import annotations

import hashlib
import json
from typing import Any


def _digest(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def verify_receipt(receipt: dict[str, Any]) -> bool:
    """Verify a receipt using only stdlib code and the exported receipt data."""
    expected = receipt.get("receipt_sha256")
    if not isinstance(expected, str) or len(expected) != 64:
        return False
    unsigned = dict(receipt)
    unsigned.pop("receipt_sha256", None)
    return expected == _digest(unsigned)


def verify_jsonl(path: str) -> tuple[int, int]:
    """Return (valid, invalid) receipt counts without importing mcpgate."""
    valid = invalid = 0
    with open(path, encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            try:
                value = json.loads(line)
                if isinstance(value, dict) and verify_receipt(value):
                    valid += 1
                else:
                    invalid += 1
            except (json.JSONDecodeError, OSError):
                invalid += 1
    return valid, invalid
