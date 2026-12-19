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


def _canonical(value: Any) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def request_digest(
    tool: str,
    args: dict[str, Any],
    *,
    tenant: str,
    requester: str,
    policy_context: dict[str, Any] | None = None,
) -> str:
    return hashlib.sha256(_canonical({
        "tool": tool,
        "args": args,
        "tenant": tenant,
        "requester": requester,
        "policy_context": policy_context or {},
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
    revoked: bool = False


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
        policy_context: dict[str, Any] | None = None,
        ttl: timedelta = timedelta(minutes=10),
    ) -> Approval:
        if requester.is_expired():
            raise ValueError("expired requester identity")
        if ttl <= timedelta(0):
            raise ValueError("approval TTL must be positive")
        approval = Approval(
            approval_id=secrets.token_urlsafe(18),
            digest=request_digest(
                tool, args, tenant=requester.tenant, requester=requester.subject,
                policy_context=policy_context,
            ),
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
        if approval.revoked:
            raise PermissionError("approval has been revoked")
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
        *,
        policy_context: dict[str, Any] | None = None,
    ) -> Approval:
        approval = self._get(approval_id)
        self._check_live(approval)
        if approval.revoked or approval.consumed or not approval.approver or not approval.signature:
            raise PermissionError("approval is missing, already consumed, or not approved")
        digest = request_digest(
            tool, args, tenant=principal.tenant, requester=principal.subject,
            policy_context=policy_context,
        )
        if principal.tenant != approval.tenant or digest != approval.digest:
            raise PermissionError("approval does not match this request")
        if not hmac.compare_digest(
            approval.signature, self._sign(approval.approval_id, approval.digest, approval.approver)
        ):
            raise PermissionError("approval signature is invalid")
        updated = Approval(**{**approval.__dict__, "consumed": True})
        self._items[approval_id] = updated
        return updated

    def revoke(self, approval_id: str) -> Approval:
        approval = self._get(approval_id)
        if approval.consumed:
            raise PermissionError("consumed approval cannot be revoked")
        updated = Approval(**{**approval.__dict__, "revoked": True})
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


class SQLiteApprovalStore(ApprovalStore):
    """SQLite-backed approval authority with atomic approval consumption.

    SQLite is suitable for a single-node deployment and local recovery tests.
    Multi-node production deployments require a shared transactional database.
    """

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
                approver TEXT,
                signature TEXT,
                consumed INTEGER NOT NULL DEFAULT 0,
                revoked INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        self._db.commit()
        columns = {row["name"] for row in self._db.execute("PRAGMA table_info(approvals)")}
        if "revoked" not in columns:
            self._db.execute("ALTER TABLE approvals ADD COLUMN revoked INTEGER NOT NULL DEFAULT 0")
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
            approver=row["approver"],
            signature=row["signature"],
            consumed=bool(row["consumed"]),
            revoked=bool(row["revoked"]),
        )

    def _get(self, approval_id: str) -> Approval:
        row = self._db.execute(
            "SELECT * FROM approvals WHERE approval_id = ?", (approval_id,)
        ).fetchone()
        if row is None:
            raise PermissionError("unknown approval")
        return self._from_row(row)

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
        approval = Approval(
            approval_id=secrets.token_urlsafe(18),
            digest=request_digest(
                tool, args, tenant=requester.tenant, requester=requester.subject,
                policy_context=policy_context,
            ),
            tenant=requester.tenant,
            requester=requester.subject,
            required_role=required_role,
            expires_at=datetime.now(timezone.utc) + ttl,
        )
        with self._lock:
            self._db.execute(
                """
                INSERT INTO approvals
                (approval_id, digest, tenant, requester, required_role, expires_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    approval.approval_id,
                    approval.digest,
                    approval.tenant,
                    approval.requester,
                    approval.required_role,
                    approval.expires_at.isoformat(),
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
                if approver.is_expired() or approver.tenant != approval.tenant:
                    raise PermissionError("approver identity is invalid for this approval")
                if approver.subject == approval.requester:
                    raise PermissionError("requester cannot approve its own action")
                if approval.required_role not in approver.roles:
                    raise PermissionError("approver lacks required role")
                if approval.revoked:
                    raise PermissionError("approval has been revoked")
                if approval.approver:
                    raise PermissionError("approval has already been approved")
                signature = self._sign(approval.approval_id, approval.digest, approver.subject)
                self._db.execute(
                    "UPDATE approvals SET approver = ?, signature = ? WHERE approval_id = ? AND approver IS NULL",
                    (approver.subject, signature, approval_id),
                )
                self._db.commit()
                return self._get(approval_id)
            except Exception:
                self._db.rollback()
                raise

    def consume(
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
                if approval.revoked or approval.consumed or not approval.approver or not approval.signature:
                    raise PermissionError("approval is missing, already consumed, or not approved")
                digest = request_digest(
                    tool, args, tenant=principal.tenant, requester=principal.subject,
                    policy_context=policy_context,
                )
                if principal.tenant != approval.tenant or digest != approval.digest:
                    raise PermissionError("approval does not match this request")
                if not hmac.compare_digest(
                    approval.signature, self._sign(approval.approval_id, approval.digest, approval.approver)
                ):
                    raise PermissionError("approval signature is invalid")
                updated = self._db.execute(
                    "UPDATE approvals SET consumed = 1 WHERE approval_id = ? AND consumed = 0",
                    (approval_id,),
                )
                if updated.rowcount != 1:
                    raise PermissionError("approval is missing, already consumed, or not approved")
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
                self._db.execute(
                    "UPDATE approvals SET revoked = 1 WHERE approval_id = ? AND consumed = 0",
                    (approval_id,),
                )
                self._db.commit()
                return self._get(approval_id)
            except Exception:
                self._db.rollback()
                raise
