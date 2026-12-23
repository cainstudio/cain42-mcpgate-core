from __future__ import annotations

import hashlib
import hmac
import json
from typing import Any

from .engine import _sha256_obj, load_receipt_key


def check_receipt(receipt: Any, key: bytes | None = None) -> str:
    """Return "authentic", "unsigned" (digest matches, origin unproven) or "invalid"."""
    if not isinstance(receipt, dict):
        return "invalid"
    unsigned = dict(receipt)
    tag = unsigned.pop("receipt_hmac_sha256", None)
    expected = unsigned.pop("receipt_sha256", None)
    if not isinstance(expected, str) or expected != _sha256_obj(unsigned):
        return "invalid"
    key = key or load_receipt_key()
    if tag is None or key is None:
        return "unsigned"
    good = hmac.new(key, expected.encode("ascii"), hashlib.sha256).hexdigest()
    return "authentic" if isinstance(tag, str) and hmac.compare_digest(tag.encode(), good.encode()) else "invalid"


def verify_receipt(receipt: Any, key: bytes | None = None) -> bool:
    """True only for a receipt proven to come from a holder of the key."""
    return check_receipt(receipt, key) == "authentic"


def verify_jsonl(path: str, key: bytes | None = None) -> tuple[int, int]:
    """Return (authentic, not authentic) receipt counts."""
    good = bad = 0
    with open(path, encoding="utf-8") as stream:
        for line in stream:
            if not line.strip():
                continue
            try:
                ok = verify_receipt(json.loads(line), key)
            except json.JSONDecodeError:
                ok = False
            good, bad = good + ok, bad + (not ok)
    return good, bad
