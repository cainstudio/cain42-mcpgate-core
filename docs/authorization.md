# Authorization and approvals

MCPGate's policy evaluator remains the final decision for tool calls. The
`mcpgate.access` module provides trusted application-side identity primitives:

```python
from mcpgate import AuthorizationRequest, Authorizer, Grant, Principal

agent = Principal(
    "agent-1",
    kind="agent",
    tenant="acme",
    roles=frozenset({"reader"}),
    attributes={"environment": "dev"},
)
authorizer = Authorizer([
    Grant("reader", tool="read_*", resource="repo:*", environment="dev"),
])
allowed = authorizer.authorize(
    AuthorizationRequest(agent, "read_file", resource="repo:one", environment="dev"),
    tenant="acme",
)
```

The authorizer fails closed for expired identities and tenant mismatches. A
principal's self-asserted role is not an authentication mechanism; callers must
populate `Principal` only after validating credentials in a trusted
authentication layer. JWT, OAuth/OIDC, JWKS, SSO, and workload-identity
validation are not implemented by this release.

`ApprovalStore` provides a bounded in-process approval primitive. It binds the
exact tool arguments and tenant to an approval, rejects self-approval, requires
an independent role-bearing approver, signs the approval with an HMAC key, and
consumes it once. It is not a durable multi-node approval queue and should not
be presented as production persistence until backed by a shared transactional
store.

Neither primitive bypasses the existing policy evaluator. A successful
authorization or approval must still be enforced by the trusted execution
boundary before a tool is run. The current `proxy` command does not execute
tools or provide a durable approval service.
