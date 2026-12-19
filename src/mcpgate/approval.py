from __future__ import annotations

import hashlib
import hmac
import json
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from .access import Principal


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def request_digest(tool: str, args: dict[str, Any], *, tenant: str, requester: str) -> str:
    return hashlib.sha256(_canonical({
        "tool": tool, "args": args, "tenant": tenant, "requester": requester,
    })).hexdigest()


@dataclass(frozen=True)
class Approval:
    approval_id: str
    digest: str
    tenant: str
    requester: str
    required_role: str
    expires_at: datetime
    approver: str | None = None
    signature: str | None = None
    consumed: bool = False


class ApprovalStore:
    """In-memory approval authority for one gateway process.

    Production deployments must replace this with a durable, shared store.
    The execution check consumes an approval exactly once.
    """

    def __init__(self, signing_key: bytes):
        if not signing_key:
            raise ValueError("approval signing key must not be empty")
        self._key = signing_key
        self._items: dict[str, Approval] = {}

    def create(
        self,
        requester: Principal,
        tool: str,
        args: dict[str, Any],
        *,
        required_role: str,
        ttl: timedelta = timedelta(minutes=10),
    ) -> Approval:
        if requester.is_expired():
            raise ValueError("expired requester identity")
        if ttl <= timedelta(0):
            raise ValueError("approval TTL must be positive")
        approval = Approval(
            approval_id=secrets.token_urlsafe(18),
            digest=request_digest(tool, args, tenant=requester.tenant, requester=requester.subject),
            tenant=requester.tenant,
            requester=requester.subject,
            required_role=required_role,
            expires_at=datetime.now(timezone.utc) + ttl,
        )
        self._items[approval.approval_id] = approval
        return approval

    def approve(self, approval_id: str, approver: Principal) -> Approval:
        approval = self._get(approval_id)
        self._check_live(approval)
        if approver.is_expired() or approver.tenant != approval.tenant:
            raise PermissionError("approver identity is invalid for this approval")
        if approver.subject == approval.requester:
            raise PermissionError("requester cannot approve its own action")
        if approval.required_role not in approver.roles:
            raise PermissionError("approver lacks required role")
        signature = self._sign(approval.approval_id, approval.digest, approver.subject)
        updated = Approval(**{**approval.__dict__, "approver": approver.subject, "signature": signature})
        self._items[approval_id] = updated
        return updated

    def consume(
        self,
        approval_id: str,
        principal: Principal,
        tool: str,
        args: dict[str, Any],
    ) -> Approval:
        approval = self._get(approval_id)
        self._check_live(approval)
        if approval.consumed or not approval.approver or not approval.signature:
            raise PermissionError("approval is missing, already consumed, or not approved")
        digest = request_digest(tool, args, tenant=principal.tenant, requester=principal.subject)
        if principal.tenant != approval.tenant or digest != approval.digest:
            raise PermissionError("approval does not match this request")
        if not hmac.compare_digest(
            approval.signature, self._sign(approval.approval_id, approval.digest, approval.approver)
        ):
            raise PermissionError("approval signature is invalid")
        updated = Approval(**{**approval.__dict__, "consumed": True})
        self._items[approval_id] = updated
        return updated

    def _get(self, approval_id: str) -> Approval:
        try:
            return self._items[approval_id]
        except KeyError as exc:
            raise PermissionError("unknown approval") from exc

    @staticmethod
    def _check_live(approval: Approval) -> None:
        if approval.expires_at <= datetime.now(timezone.utc):
            raise PermissionError("approval expired")

    def _sign(self, approval_id: str, digest: str, approver: str) -> str:
        return hmac.new(
            self._key, _canonical({"approval_id": approval_id, "digest": digest, "approver": approver}), hashlib.sha256
        ).hexdigest()
