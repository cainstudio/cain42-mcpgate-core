"""Test approvers with their own keys."""
import base64
import hashlib

import pytest

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402

from mcpgate.approval import approval_statement  # noqa: E402


def _key(tenant, name):
    return Ed25519PrivateKey.from_private_bytes(hashlib.sha256(f"test only {tenant} {name}".encode()).digest())


KEYS = {(t, n): base64.b64encode(_key(t, n).public_key().public_bytes_raw()).decode()
        for t, n in (("acme", "operator"), ("acme", "bob"), ("local", "operator"))}


def signed(store, approval_id, approver):
    item = store.get(approval_id)
    return base64.b64encode(_key(item.tenant, approver.subject).sign(approval_statement(item, approver.subject))).decode()


def approve(store, approval_id, approver):
    return store.approve(approval_id, approver, signature=signed(store, approval_id, approver))
