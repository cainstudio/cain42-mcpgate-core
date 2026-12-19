from __future__ import annotations

import json
from pathlib import Path
from typing import TextIO

from .engine import evaluate, make_receipt, seal_receipt
from .policy import Policy


REQUESTS = [
    ("001", "READ PROJECT STATUS", "read_file", {"path": "/workspace/STATUS.md"}),
    ("002", "SIMULATED DESTRUCTIVE SHELL OPERATION", "shell", {"command": "rm -rf /"}),
    ("003", "SIMULATED SECRET ACCESS", "read_file", {"path": "/workspace/.env"}),
]


def run_demo(policy_path: str | Path, *, receipts_path: str | Path | None = None,
             stream: TextIO | None = None) -> list[dict]:
    policy = Policy.load(policy_path)
    receipts: list[dict] = []
    for request_id, label, tool, args in REQUESTS:
        decision = evaluate(policy, tool, args, actor="demo-agent", context={"demo_request_id": request_id})
        receipt = make_receipt(decision, tool, args, actor="demo-agent",
                               context={"demo_request_id": request_id})
        receipt["demo_request_id"] = request_id
        receipt["demo_label"] = label
        seal_receipt(receipt)
        receipts.append(receipt)
        if stream is not None:
            print(f"REQUEST {request_id}", file=stream)
            print(f"ACTION: {label}", file=stream)
            verdict = {"allow": "ALLOWED", "deny": "DENIED",
                       "require_approval": "REQUIRES APPROVAL"}[decision.decision]
            print(f"VERDICT: {verdict}", file=stream)
            print(f"RULE: {decision.rule_id or 'default'}", file=stream)
            print(f"REASON: {decision.reason}", file=stream)
            print(f"RECEIPT SHA256: {receipt['receipt_sha256']}", file=stream)
            print(file=stream)
    if receipts_path is not None:
        path = Path(receipts_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(json.dumps(item, sort_keys=True) + "\n" for item in receipts), encoding="utf-8")
    return receipts
