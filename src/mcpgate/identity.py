from __future__ import annotations

import hmac
from collections.abc import Mapping
from typing import Protocol

from .access import Principal


class AuthenticationError(PermissionError):
    """Raised when an HTTP request has no trusted authenticated identity."""


class Authenticator(Protocol):
    def authenticate(self, headers: Mapping[str, str]) -> Principal:
        ...


class RejectAllAuthenticator:
    def authenticate(self, headers: Mapping[str, str]) -> Principal:
        raise AuthenticationError("authentication is not configured")


class StaticBearerAuthenticator:
    """Small local adapter for tests and development.

    This is not OAuth/OIDC. It provides a trusted middleware boundary without
    treating arbitrary identity or tenant headers as credentials.
    """

    def __init__(self, token: str, principal: Principal):
        if not token:
            raise ValueError("bearer token must not be empty")
        self._token = token
        self._principal = principal

    def authenticate(self, headers: Mapping[str, str]) -> Principal:
        value = headers.get("Authorization", "")
        scheme, _, supplied = value.partition(" ")
        if scheme.lower() != "bearer" or not supplied or not hmac.compare_digest(
            supplied, self._token
        ):
            raise AuthenticationError("invalid bearer credentials")
        if self._principal.is_expired():
            raise AuthenticationError("authenticated identity is expired")
        return self._principal
