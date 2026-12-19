"""CAIN-42 MCPGate Core (open-core).

Default-deny policy enforcement for AI agent tool calls.
"""

from .access import AuthorizationRequest, Authorizer, Grant, Principal
from .approval import Approval, ApprovalStore, SQLiteApprovalStore
from .identity import AuthenticationError, StaticBearerAuthenticator

__all__ = [
    "Approval",
    "ApprovalStore",
    "SQLiteApprovalStore",
    "AuthenticationError",
    "StaticBearerAuthenticator",
    "AuthorizationRequest",
    "Authorizer",
    "Grant",
    "Principal",
    "__version__",
]
__version__ = "0.2.0rc1"
