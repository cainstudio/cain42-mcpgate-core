import json
import os
import pathlib
import subprocess
import sys

import pytest

from mcpgate.demo import run_demo
from mcpgate.engine import RECEIPT_KEY_ENV, evaluate, make_receipt, seal_receipt
from mcpgate.policy import Policy
from mcpgate.verify import check_receipt, verify_jsonl, verify_receipt

SCRIPT = str(pathlib.Path(__file__).resolve().parents[1] / "verification" / "verify_receipts.py")
POLICY = Policy.from_dict({"name": "t", "default": "deny", "rules": []})


@pytest.fixture
def key(tmp_path, monkeypatch):
    path = tmp_path / "receipt.key"
    path.write_text("k" * 64)
    monkeypatch.setenv(RECEIPT_KEY_ENV, str(path))
    return path


def receipt():
    return make_receipt(evaluate(POLICY, "shell", {"command": "ls"}), "shell", {"command": "ls"})


def offline(path, *flags, key=None):
    env = {k: v for k, v in os.environ.items() if k != RECEIPT_KEY_ENV}
    if key:
        env[RECEIPT_KEY_ENV] = str(key)
    result = subprocess.run([sys.executable, "-I", SCRIPT, *flags, str(path)], capture_output=True, text=True, env=env)
    return result.returncode, json.loads(result.stdout)


def test_signed_receipt_is_authentic_and_edits_are_invalid(key, tmp_path):
    good = receipt()
    assert verify_receipt(good)
    edited = json.loads(json.dumps(good))
    edited["request"]["args"]["command"] = "rm -rf /"
    assert check_receipt(edited) == "invalid"
    path = tmp_path / "receipts.jsonl"
    path.write_text(json.dumps(good) + "\n" + '{"bad": true}\n')
    assert verify_jsonl(str(path)) == (1, 1)
    assert offline(path, key=key) == (1, {"authentic": 1, "unsigned": 0, "invalid": 1})


def test_forged_allow_receipt_is_not_accepted(key, tmp_path, monkeypatch):
    """Four-target audit, attack 11: a receipt made without the key must not verify."""
    monkeypatch.delenv(RECEIPT_KEY_ENV)
    forged = receipt()
    forged["decision"]["decision"] = "allow"
    seal_receipt(forged)
    assert not verify_receipt(forged)
    monkeypatch.setenv(RECEIPT_KEY_ENV, str(key))
    assert not verify_receipt(forged)
    path = tmp_path / "forged.jsonl"
    path.write_text(json.dumps(forged) + "\n")
    assert offline(path, key=key)[0] == 1
    assert offline(path)[0] == 1
    assert offline(path, "--integrity-only") == (0, {"authentic": 0, "unsigned": 1, "invalid": 0})
    wrong = seal_receipt(dict(forged), key=b"w" * 64)
    assert check_receipt(wrong) == "invalid"


def test_empty_receipt_file_is_not_a_pass(key, tmp_path):
    path = tmp_path / "empty.jsonl"
    path.write_text("")
    assert offline(path, key=key)[0] == 1


def test_unusable_key_is_an_error_not_an_unsigned_receipt(key):
    key.write_text("short")
    with pytest.raises(ValueError):
        receipt()


def test_demo_receipts_remain_verifiable_after_metadata_is_added(key, tmp_path):
    path = tmp_path / "demo.jsonl"
    run_demo("policies/examples/default-deny.json", receipts_path=path)
    assert verify_jsonl(str(path)) == (3, 0)
