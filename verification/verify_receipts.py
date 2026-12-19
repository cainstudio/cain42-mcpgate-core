#!/usr/bin/env python3
"""Offline receipt verifier; intentionally imports no MCPGate modules."""

from __future__ import annotations

import hashlib
import json
import sys
from typing import Any


def digest(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return hashlib.sha256(payload).hexdigest()


def verify(value: object) -> bool:
    if not isinstance(value, dict):
        return False
    expected = value.get("receipt_sha256")
    if not isinstance(expected, str) or len(expected) != 64:
        return False
    unsigned = dict(value)
    unsigned.pop("receipt_sha256", None)
    return expected == digest(unsigned)


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print(f"usage: {argv[0]} RECEIPTS.jsonl", file=sys.stderr)
        return 2
    valid = invalid = 0
    with open(argv[1], encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            try:
                if verify(json.loads(line)):
                    valid += 1
                else:
                    invalid += 1
            except (json.JSONDecodeError, OSError):
                invalid += 1
    print(json.dumps({"valid": valid, "invalid": invalid}))
    return 0 if invalid == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
