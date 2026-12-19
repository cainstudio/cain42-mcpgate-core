import json
import subprocess
import sys

from mcpgate.engine import evaluate, make_receipt
from mcpgate.demo import run_demo
from mcpgate.policy import Policy
from mcpgate.verify import verify_jsonl, verify_receipt


def test_receipt_verifier_recomputes_digest(tmp_path):
    policy = Policy.from_dict({"name": "t", "default": "deny", "rules": []})
    receipt = make_receipt(evaluate(policy, "shell", {"command": "ls"}), "shell", {"command": "ls"})
    assert verify_receipt(receipt)
    receipt["request"]["args"]["command"] = "rm -rf /"
    assert not verify_receipt(receipt)

    path = tmp_path / "receipts.jsonl"
    path.write_text(json.dumps(make_receipt(evaluate(policy, "x"), "x")) + "\n" + '{"bad": true}\n')
    assert verify_jsonl(str(path)) == (1, 1)


def test_offline_verifier_does_not_require_package_import(tmp_path):
    policy = Policy.from_dict({"name": "t", "default": "deny", "rules": []})
    path = tmp_path / "receipts.jsonl"
    path.write_text(json.dumps(make_receipt(evaluate(policy, "x"), "x")) + "\n")
    script = "verification/verify_receipts.py"
    result = subprocess.run([sys.executable, script, str(path)], capture_output=True, text=True, check=False)
    assert result.returncode == 0
    assert json.loads(result.stdout) == {"valid": 1, "invalid": 0}


def test_demo_receipts_remain_verifiable_after_metadata_is_added(tmp_path):
    path = tmp_path / "demo.jsonl"
    run_demo("policies/examples/default-deny.json", receipts_path=path)
    assert verify_jsonl(str(path)) == (3, 0)
