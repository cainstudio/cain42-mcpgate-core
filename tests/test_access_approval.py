from datetime import datetime, timedelta, timezone

import pytest

from mcpgate.access import AuthorizationRequest, Authorizer, Grant, Principal
from mcpgate.approval import ApprovalStore, SQLiteApprovalStore


def test_authorizer_requires_role_attribute_and_tenant():
    principal = Principal(
        "agent-1", kind="agent", tenant="acme", roles=frozenset({"reader"}),
        attributes={"environment": "dev"},
    )
    authorizer = Authorizer([
        Grant("reader", tool="read_*", resource="repo:*", environment="dev",
              attributes={"environment": "dev"})
    ])
    request = AuthorizationRequest(principal, "read_file", resource="repo:one", environment="dev")
    assert authorizer.authorize(request, tenant="acme")
    assert not authorizer.authorize(request, tenant="other")
    assert not authorizer.authorize(AuthorizationRequest(principal, "delete_file", resource="repo:one"))


def test_expired_identity_is_denied():
    principal = Principal(
        "agent-1", roles=frozenset({"reader"}),
        expires_at=datetime.now(timezone.utc) - timedelta(seconds=1),
    )
    assert not Authorizer([Grant("reader")]).authorize(AuthorizationRequest(principal, "read"))


def test_approval_requires_independent_approver_and_is_single_use():
    requester = Principal("agent", kind="agent", tenant="acme")
    approver = Principal("operator", tenant="acme", roles=frozenset({"approver"}))
    store = ApprovalStore(b"test-key", gateway_signs=True)
    approval = store.create(requester, "deploy", {"env": "prod"}, required_role="approver")
    with pytest.raises(PermissionError):
        store.approve(approval.approval_id, requester)
    store.approve(approval.approval_id, approver)
    store.consume(approval.approval_id, requester, "deploy", {"env": "prod"})
    with pytest.raises(PermissionError):
        store.consume(approval.approval_id, requester, "deploy", {"env": "prod"})


def test_approval_binds_exact_arguments_and_tenant():
    requester = Principal("agent", kind="agent", tenant="acme")
    approver = Principal("operator", tenant="acme", roles=frozenset({"approver"}))
    store = ApprovalStore(b"test-key", gateway_signs=True)
    approval = store.create(requester, "delete", {"id": 1}, required_role="approver")
    store.approve(approval.approval_id, approver)
    with pytest.raises(PermissionError):
        store.consume(approval.approval_id, requester, "delete", {"id": 2})


def test_sqlite_approval_store_recovers_after_restart(tmp_path):
    path = str(tmp_path / "approvals.db")
    requester = Principal("agent", kind="agent", tenant="acme")
    approver = Principal("operator", tenant="acme", roles=frozenset({"approver"}))
    first = SQLiteApprovalStore(path, b"test-key", gateway_signs=True)
    approval = first.create(requester, "deploy", {"env": "prod"}, required_role="approver")
    first.close()

    second = SQLiteApprovalStore(path, b"test-key", gateway_signs=True)
    second.approve(approval.approval_id, approver)
    consumed = second.consume(approval.approval_id, requester, "deploy", {"env": "prod"})
    assert consumed.consumed is True
    second.close()


def test_approval_binds_policy_context_and_supports_revocation():
    requester = Principal("agent", tenant="acme")
    approver = Principal("operator", tenant="acme", roles=frozenset({"approver"}))
    store = ApprovalStore(b"test-key", gateway_signs=True)
    approval = store.create(
        requester, "deploy", {"env": "prod"}, required_role="approver",
        policy_context={"policy": "v2"},
    )
    store.approve(approval.approval_id, approver)
    with pytest.raises(PermissionError):
        store.consume(
            approval.approval_id, requester, "deploy", {"env": "prod"},
            policy_context={"policy": "v3"},
        )
    store.revoke(approval.approval_id)
    with pytest.raises(PermissionError):
        store.consume(
            approval.approval_id, requester, "deploy", {"env": "prod"},
            policy_context={"policy": "v2"},
        )
