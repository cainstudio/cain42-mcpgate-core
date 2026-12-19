from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from fnmatch import fnmatch
from typing import Any


def _now() -> datetime:
    return datetime.now(timezone.utc)


@dataclass(frozen=True)
class Principal:
    """Trusted identity supplied by the gateway's authentication layer."""

    subject: str
    kind: str = "user"
    tenant: str = "default"
    roles: frozenset[str] = frozenset()
    attributes: dict[str, Any] = field(default_factory=dict)
    expires_at: datetime | None = None

    def is_expired(self, now: datetime | None = None) -> bool:
        return self.expires_at is not None and self.expires_at <= (now or _now())


@dataclass(frozen=True)
class AuthorizationRequest:
    principal: Principal
    tool: str
    action: str = "execute"
    resource: str = "*"
    environment: str = "default"
    context: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Grant:
    role: str
    tool: str = "*"
    action: str = "*"
    resource: str = "*"
    environment: str = "*"
    attributes: dict[str, Any] = field(default_factory=dict)

    def matches(self, request: AuthorizationRequest) -> bool:
        return (
            self.role in request.principal.roles
            and fnmatch(request.tool, self.tool)
            and fnmatch(request.action, self.action)
            and fnmatch(request.resource, self.resource)
            and fnmatch(request.environment, self.environment)
            and all(request.principal.attributes.get(k) == v for k, v in self.attributes.items())
        )


class Authorizer:
    """Fail-closed RBAC/ABAC authorizer with tenant isolation."""

    def __init__(self, grants: list[Grant] | tuple[Grant, ...] = ()):
        self._grants = tuple(grants)

    def authorize(self, request: AuthorizationRequest, *, tenant: str | None = None) -> bool:
        if request.principal.is_expired():
            return False
        if tenant is not None and request.principal.tenant != tenant:
            return False
        return any(grant.matches(request) for grant in self._grants)
