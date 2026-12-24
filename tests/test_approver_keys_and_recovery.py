"""Second audit, MG-17 (who can make an approval) and MG-20 (an approval left executing by a crash)."""
import base64
import hmac
from dataclasses import replace

import pytest

from mcpgate.access import Principal
from mcpgate.approval import ApprovalStore, SQLiteApprovalStore, approval_statement
from approvers import KEYS, approve

pytest.importorskip("cryptography")
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey  # noqa: E402

AGENT = Principal("agent", kind="agent", tenant="acme")
BOB = Principal("bob", tenant="acme", roles=frozenset({"approver"}))
EVE = Principal("eve", tenant="acme", roles=frozenset({"approver"}))
GATEWAY_KEY = b"gateway-key-known-to-the-attacker"


def person():
    key = Ed25519PrivateKey.generate()
    return key, base64.b64encode(key.public_key().public_bytes_raw()).decode()


def sign(key, approval, who):
    return base64.b64encode(key.sign(approval_statement(approval, who))).decode()


@pytest.fixture(params=["memory", "sqlite"])
def make(request, tmp_path):
    def build(keys=None):
        if request.param == "memory":
            return ApprovalStore(GATEWAY_KEY, approver_keys=keys or KEYS)
        return SQLiteApprovalStore(str(tmp_path / "a.db"), GATEWAY_KEY, approver_keys=keys or KEYS)
    return build


def ask(store, args=None):
    return store.create(AGENT, "deploy", args or {"env": "prod"}, required_role="approver")


def test_own_signature_is_required_and_bound(make):
    bob, public = person()
    store = make({("acme", "bob"): public})
    one, two = ask(store), ask(store, {"env": "test"})
    stranger, _ = person()
    for bad in (None, "", "%%%", sign(stranger, one, "bob"), sign(bob, two, "bob"), sign(bob, one, "eve"),
                hmac.new(GATEWAY_KEY, one.digest.encode(), "sha256").hexdigest()):
        with pytest.raises(PermissionError):
            store.approve(one.approval_id, BOB, signature=bad)
    with pytest.raises(PermissionError):
        store.approve(one.approval_id, EVE, signature=sign(bob, one, "eve"))
    store.approve(one.approval_id, BOB, signature=sign(bob, one, "bob"))
    store.consume(one.approval_id, AGENT, "deploy", {"env": "prod"})
    with pytest.raises(PermissionError):
        store.consume(one.approval_id, AGENT, "deploy", {"env": "prod"})


def test_gateway_key_holder_cannot_write_an_approval_into_the_store(tmp_path):
    _, public = person()
    store = SQLiteApprovalStore(str(tmp_path / "a.db"), GATEWAY_KEY, approver_keys={("acme", "bob"): public})
    item = ask(store)
    store._db.execute("UPDATE approvals SET state='APPROVED', approver='bob', signature=? WHERE approval_id=?",
                      (hmac.new(GATEWAY_KEY, item.digest.encode(), "sha256").hexdigest(), item.approval_id))
    store._db.commit()
    with pytest.raises(PermissionError, match="signature"):
        store.claim(item.approval_id, AGENT, "deploy", {"env": "prod"})


def test_shared_or_malformed_approver_keys_are_refused(make):
    _, public = person()
    for keys in ({("acme", "bob"): public, ("acme", "eve"): public}, {("acme", "bob"): "AAAA"}):
        with pytest.raises(ValueError):
            make(keys)


@pytest.mark.parametrize("outcome", ["EXECUTED", "FAILED", "UNKNOWN"])
def test_interrupted_execution_can_be_settled_but_never_reused(make, outcome):
    store = make()
    item = ask(store)
    approve(store, item.approval_id, BOB)
    store.claim(item.approval_id, AGENT, "deploy", {"env": "prod"})      # the gateway stops here
    if isinstance(store, SQLiteApprovalStore):
        store.close()
        store = make()
    assert [a.approval_id for a in store.executing()] == [item.approval_id]
    with pytest.raises(PermissionError):
        store.resolve(item.approval_id, AGENT, outcome=outcome)          # not by the requester
    with pytest.raises(PermissionError):
        store.resolve(item.approval_id, replace(BOB, tenant="other"), outcome=outcome)
    with pytest.raises(ValueError):
        store.resolve(item.approval_id, BOB, outcome="APPROVED")
    assert store.resolve(item.approval_id, BOB, outcome=outcome).state == outcome
    assert store.executing() == []
    for again in (lambda: store.claim(item.approval_id, AGENT, "deploy", {"env": "prod"}),
                  lambda: store.approve(item.approval_id, BOB), lambda: store.revoke(item.approval_id),
                  lambda: store.complete(item.approval_id, success=True),
                  lambda: store.resolve(item.approval_id, BOB, outcome="EXECUTED")):
        with pytest.raises(PermissionError):
            again()
