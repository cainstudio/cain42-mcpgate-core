from __future__ import annotations

import hashlib
import hmac
import json
import secrets
import sqlite3
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

from .access import Principal

APPROVAL_STATES = frozenset({
    "PENDING", "APPROVED", "DENIED", "EXPIRED", "REVOKED",
    "EXECUTING", "EXECUTED", "FAILED",
})


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def request_digest(
    tool: str,
    args: dict[str, Any],
    *,
    tenant: str,
    requester: str,
    policy_context: dict[str, Any] | None = None,
    execution_nonce: str = "",
) -> str:
    return hashlib.sha256(_canonical({
        "tool": tool,
        "args": args,
        "tenant": tenant,
        "requester": requester,
        "policy_context": policy_context or {},
        "execution_nonce": execution_nonce,
    })).hexdigest()


@dataclass(frozen=True)
class Approval:
    approval_id: str
    digest: str
    tenant: str
    requester: str
    required_role: str
    expires_at: datetime
    execution_nonce: str
    state: str = "PENDING"
    approver: str | None = None
    signature: str | None = None

    @property
    def consumed(self) -> bool:
        return self.state in {"EXECUTING", "EXECUTED", "FAILED"}

    @property
    def revoked(self) -> bool:
        return self.state == "REVOKED"


class ApprovalStore:
    """Approval authority with fail-closed state transitions."""

    def __init__(self, signing_key: bytes):
        if not signing_key:
            raise ValueError("approval signing key must not be empty")
        self._key = signing_key
        self._items: dict[str, Approval] = {}
        self._lock = threading.RLock()

    def create(
        self,
        requester: Principal,
        tool: str,
        args: dict[str, Any],
        *,
        required_role: str,
        policy_context: dict[str, Any] | None = None,
        ttl: timedelta = timedelta(minutes=10),
    ) -> Approval:
        if requester.is_expired():
            raise ValueError("expired requester identity")
        if ttl <= timedelta(0):
            raise ValueError("approval TTL must be positive")
        nonce = secrets.token_urlsafe(24)
        approval = Approval(
            approval_id=secrets.token_urlsafe(18),
            digest=request_digest(
                tool, args, tenant=requester.tenant, requester=requester.subject,
                policy_context=policy_context, execution_nonce=nonce,
            ),
            tenant=requester.tenant,
            requester=requester.subject,
            required_role=required_role,
            expires_at=datetime.now(timezone.utc) + ttl,
            execution_nonce=nonce,
        )
        with self._lock:
            self._items[approval.approval_id] = approval
        return approval

    def get(self, approval_id: str) -> Approval:
        with self._lock:
            return self._get(approval_id)

    def approve(self, approval_id: str, approver: Principal) -> Approval:
        with self._lock:
            approval = self._get(approval_id)
            self._check_live(approval)
            self._check_approver(approval, approver)
            if approval.state != "PENDING":
                raise PermissionError("approval is not pending")
            signature = self._sign(approval.approval_id, approval.digest, approver.subject)
            updated = Approval(
                **{**approval.__dict__, "approver": approver.subject,
                   "signature": signature, "state": "APPROVED"}
            )
            self._items[approval_id] = updated
            return updated

    def deny(self, approval_id: str, approver: Principal) -> Approval:
        with self._lock:
            approval = self._get(approval_id)
            self._check_live(approval)
            self._check_approver(approval, approver)
            if approval.state != "PENDING":
                raise PermissionError("approval is not pending")
            updated = Approval(**{**approval.__dict__, "state": "DENIED"})
            self._items[approval_id] = updated
            return updated

    def claim(
        self,
        approval_id: str,
        principal: Principal,
        tool: str,
        args: dict[str, Any],
        *,
        policy_context: dict[str, Any] | None = None,
    ) -> Approval:
        with self._lock:
            approval = self._get(approval_id)
            self._check_live(approval)
            if approval.state != "APPROVED" or not approval.approver or not approval.signature:
                raise PermissionError("approval is missing, expired, revoked, denied, or not approved")
            digest = request_digest(
                tool, args, tenant=principal.tenant, requester=principal.subject,
                policy_context=policy_context, execution_nonce=approval.execution_nonce,
            )
            if principal.tenant != approval.tenant or principal.subject != approval.requester or digest != approval.digest:
                raise PermissionError("approval does not match this request")
            if not hmac.compare_digest(
                approval.signature, self._sign(approval.approval_id, approval.digest, approval.approver)
            ):
                raise PermissionError("approval signature is invalid")
            updated = Approval(**{**approval.__dict__, "state": "EXECUTING"})
            self._items[approval_id] = updated
            return updated

    def complete(self, approval_id: str, *, success: bool) -> Approval:
        with self._lock:
            approval = self._get(approval_id)
            if approval.state != "EXECUTING":
                raise PermissionError("approval is not executing")
            updated = Approval(**{
                **approval.__dict__, "state": "EXECUTED" if success else "FAILED"
            })
            self._items[approval_id] = updated
            return updated

    def consume(
        self,
        approval_id: str,
        principal: Principal,
        tool: str,
        args: dict[str, Any],
        *,
        policy_context: dict[str, Any] | None = None,
    ) -> Approval:
        self.claim(approval_id, principal, tool, args, policy_context=policy_context)
        return self.complete(approval_id, success=True)

    def revoke(self, approval_id: str) -> Approval:
        with self._lock:
            approval = self._get(approval_id)
            if approval.consumed:
                raise PermissionError("consumed approval cannot be revoked")
            if approval.state in {"DENIED", "EXPIRED", "REVOKED"}:
                raise PermissionError("approval is not revocable")
            updated = Approval(**{**approval.__dict__, "state": "REVOKED"})
            self._items[approval_id] = updated
            return updated

    @staticmethod
    def _check_approver(approval: Approval, approver: Principal) -> None:
        if approver.is_expired() or approver.tenant != approval.tenant:
            raise PermissionError("approver identity is invalid for this approval")
        if approver.subject == approval.requester:
            raise PermissionError("requester cannot approve its own action")
        if approval.required_role not in approver.roles:
            raise PermissionError("approver lacks required role")

    def _get(self, approval_id: str) -> Approval:
        try:
            return self._items[approval_id]
        except KeyError as exc:
            raise PermissionError("unknown approval") from exc

    def _check_live(self, approval: Approval) -> None:
        if approval.expires_at <= datetime.now(timezone.utc):
            if approval.state in {"PENDING", "APPROVED"}:
                self._items[approval.approval_id] = Approval(
                    **{**approval.__dict__, "state": "EXPIRED"}
                )
            raise PermissionError("approval expired")

    def _sign(self, approval_id: str, digest: str, approver: str) -> str:
        return hmac.new(
            self._key,
            _canonical({"approval_id": approval_id, "digest": digest, "approver": approver}),
            hashlib.sha256,
        ).hexdigest()


class SQLiteApprovalStore(ApprovalStore):
    """SQLite-backed approval authority with atomic claim and completion."""

    def __init__(self, path: str, signing_key: bytes):
        super().__init__(signing_key)
        self._db = sqlite3.connect(path, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._lock = threading.RLock()
        self._db.execute(
            """
            CREATE TABLE IF NOT EXISTS approvals (
                approval_id TEXT PRIMARY KEY,
                digest TEXT NOT NULL,
                tenant TEXT NOT NULL,
                requester TEXT NOT NULL,
                required_role TEXT NOT NULL,
                expires_at TEXT NOT NULL,
                execution_nonce TEXT,
                state TEXT,
                approver TEXT,
                signature TEXT,
                consumed INTEGER NOT NULL DEFAULT 0,
                revoked INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        columns = {row["name"] for row in self._db.execute("PRAGMA table_info(approvals)")}
        if "execution_nonce" not in columns:
            self._db.execute("ALTER TABLE approvals ADD COLUMN execution_nonce TEXT")
        if "state" not in columns:
            self._db.execute("ALTER TABLE approvals ADD COLUMN state TEXT")
        if "revoked" not in columns:
            self._db.execute("ALTER TABLE approvals ADD COLUMN revoked INTEGER NOT NULL DEFAULT 0")
        self._db.execute(
            "UPDATE approvals SET execution_nonce = COALESCE(execution_nonce, approval_id), "
            "state = CASE WHEN state IS NOT NULL THEN state WHEN revoked = 1 THEN 'REVOKED' "
            "WHEN consumed = 1 THEN 'EXECUTED' WHEN approver IS NOT NULL THEN 'APPROVED' "
            "ELSE 'PENDING' END"
        )
        self._db.commit()

    def close(self) -> None:
        with self._lock:
            self._db.close()

    @staticmethod
    def _from_row(row: sqlite3.Row) -> Approval:
        return Approval(
            approval_id=row["approval_id"],
            digest=row["digest"],
            tenant=row["tenant"],
            requester=row["requester"],
            required_role=row["required_role"],
            expires_at=datetime.fromisoformat(row["expires_at"]),
            execution_nonce=row["execution_nonce"] or row["approval_id"],
            state=row["state"] or "PENDING",
            approver=row["approver"],
            signature=row["signature"],
        )

    def _get(self, approval_id: str) -> Approval:
        row = self._db.execute(
            "SELECT * FROM approvals WHERE approval_id = ?", (approval_id,)
        ).fetchone()
        if row is None:
            raise PermissionError("unknown approval")
        return self._from_row(row)

    def _check_live(self, approval: Approval) -> None:
        if approval.expires_at <= datetime.now(timezone.utc):
            if approval.state in {"PENDING", "APPROVED"}:
                self._db.execute(
                    "UPDATE approvals SET state = 'EXPIRED' WHERE approval_id = ?",
                    (approval.approval_id,),
                )
                self._db.commit()
            raise PermissionError("approval expired")

    def create(
        self,
        requester: Principal,
        tool: str,
        args: dict[str, Any],
        *,
        required_role: str,
        policy_context: dict[str, Any] | None = None,
        ttl: timedelta = timedelta(minutes=10),
    ) -> Approval:
        approval = super().create(
            requester, tool, args, required_role=required_role,
            policy_context=policy_context, ttl=ttl,
        )
        with self._lock:
            self._db.execute(
                """
                INSERT INTO approvals
                (approval_id, digest, tenant, requester, required_role, expires_at,
                 execution_nonce, state)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    approval.approval_id, approval.digest, approval.tenant,
                    approval.requester, approval.required_role,
                    approval.expires_at.isoformat(), approval.execution_nonce,
                    approval.state,
                ),
            )
            self._db.commit()
        return approval

    def approve(self, approval_id: str, approver: Principal) -> Approval:
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                approval = self._get(approval_id)
                self._check_live(approval)
                self._check_approver(approval, approver)
                if approval.state != "PENDING":
                    raise PermissionError("approval is not pending")
                signature = self._sign(approval.approval_id, approval.digest, approver.subject)
                updated = self._db.execute(
                    "UPDATE approvals SET approver = ?, signature = ?, state = 'APPROVED' "
                    "WHERE approval_id = ? AND state = 'PENDING'",
                    (approver.subject, signature, approval_id),
                )
                if updated.rowcount != 1:
                    raise PermissionError("approval is not pending")
                self._db.commit()
                return self._get(approval_id)
            except Exception:
                self._db.rollback()
                raise

    def deny(self, approval_id: str, approver: Principal) -> Approval:
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                approval = self._get(approval_id)
                self._check_live(approval)
                self._check_approver(approval, approver)
                if approval.state != "PENDING":
                    raise PermissionError("approval is not pending")
                self._db.execute(
                    "UPDATE approvals SET state = 'DENIED' WHERE approval_id = ? AND state = 'PENDING'",
                    (approval_id,),
                )
                self._db.commit()
                return self._get(approval_id)
            except Exception:
                self._db.rollback()
                raise

    def claim(
        self,
        approval_id: str,
        principal: Principal,
        tool: str,
        args: dict[str, Any],
        *,
        policy_context: dict[str, Any] | None = None,
    ) -> Approval:
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                approval = self._get(approval_id)
                self._check_live(approval)
                if approval.state != "APPROVED" or not approval.approver or not approval.signature:
                    raise PermissionError("approval is missing, expired, revoked, denied, or not approved")
                digest = request_digest(
                    tool, args, tenant=principal.tenant, requester=principal.subject,
                    policy_context=policy_context, execution_nonce=approval.execution_nonce,
                )
                if principal.tenant != approval.tenant or principal.subject != approval.requester or digest != approval.digest:
                    raise PermissionError("approval does not match this request")
                if not hmac.compare_digest(
                    approval.signature, self._sign(approval.approval_id, approval.digest, approval.approver)
                ):
                    raise PermissionError("approval signature is invalid")
                updated = self._db.execute(
                    "UPDATE approvals SET consumed = 1, state = 'EXECUTING' "
                    "WHERE approval_id = ? AND state = 'APPROVED'",
                    (approval_id,),
                )
                if updated.rowcount != 1:
                    raise PermissionError("approval is missing, expired, revoked, denied, or not approved")
                self._db.commit()
                return self._get(approval_id)
            except Exception:
                self._db.rollback()
                raise

    def complete(self, approval_id: str, *, success: bool) -> Approval:
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                approval = self._get(approval_id)
                if approval.state != "EXECUTING":
                    raise PermissionError("approval is not executing")
                self._db.execute(
                    "UPDATE approvals SET state = ? WHERE approval_id = ? AND state = 'EXECUTING'",
                    ("EXECUTED" if success else "FAILED", approval_id),
                )
                self._db.commit()
                return self._get(approval_id)
            except Exception:
                self._db.rollback()
                raise

    def revoke(self, approval_id: str) -> Approval:
        with self._lock:
            self._db.execute("BEGIN IMMEDIATE")
            try:
                approval = self._get(approval_id)
                if approval.consumed:
                    raise PermissionError("consumed approval cannot be revoked")
                if approval.state in {"DENIED", "EXPIRED", "REVOKED"}:
                    raise PermissionError("approval is not revocable")
                self._db.execute(
                    "UPDATE approvals SET revoked = 1, state = 'REVOKED' "
                    "WHERE approval_id = ? AND consumed = 0",
                    (approval_id,),
                )
                self._db.commit()
                return self._get(approval_id)
            except Exception:
                self._db.rollback()
                raise
