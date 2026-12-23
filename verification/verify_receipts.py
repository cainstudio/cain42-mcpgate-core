#!/usr/bin/env python3
"""Offline receipt verifier; intentionally imports no MCPGate modules.

usage: verify_receipts.py [--integrity-only] RECEIPTS.jsonl

authentic  digest matches and the HMAC matches the key in MCPGATE_RECEIPT_KEY_FILE
unsigned   digest matches, but nothing proves MCPGate wrote it: anyone can make one
invalid    digest or HMAC is wrong, or the line is not a receipt

Exit 0 only if there is at least one receipt and all are authentic. --integrity-only also
accepts unsigned receipts.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys
from pathlib import Path
from typing import Any


def digest(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    return hashlib.sha256(payload).hexdigest()


def check(value: object, key: bytes | None) -> str:
    if not isinstance(value, dict):
        return "invalid"
    unsigned = dict(value)
    tag = unsigned.pop("receipt_hmac_sha256", None)
    expected = unsigned.pop("receipt_sha256", None)
    if not isinstance(expected, str) or expected != digest(unsigned):
        return "invalid"
    if tag is None or key is None:
        return "unsigned"
    good = hmac.new(key, expected.encode("ascii"), hashlib.sha256).hexdigest()
    return "authentic" if isinstance(tag, str) and hmac.compare_digest(tag.encode(), good.encode()) else "invalid"


def main(argv: list[str]) -> int:
    args = argv[1:]
    integrity_only = "--integrity-only" in args
    args = [item for item in args if item != "--integrity-only"]
    if len(args) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    name = os.environ.get("MCPGATE_RECEIPT_KEY_FILE")
    key = Path(name).read_bytes().strip() if name else None
    if key is not None and len(key) < 32:
        print("receipt key is shorter than 32 bytes", file=sys.stderr)
        return 2
    counts = {"authentic": 0, "unsigned": 0, "invalid": 0}
    with open(args[0], encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            try:
                counts[check(json.loads(line), key)] += 1
            except ValueError:
                counts["invalid"] += 1
    print(json.dumps(counts))
    accepted = counts["authentic"] + (counts["unsigned"] if integrity_only else 0)
    return 0 if accepted and accepted == sum(counts.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
