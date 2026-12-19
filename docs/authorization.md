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

`ApprovalStore` provides a bounded in-process approval primitive. The
`SQLiteApprovalStore` variant persists the same records across process
restarts and consumes them transactionally for single-node deployments. Both
variants bind the exact tool arguments and tenant, reject self-approval,
require an independent role-bearing approver, sign the approval with an HMAC
key, and consume it once. SQLite is not a durable multi-node approval queue;
multi-approver workflows, and shared production database support remain future
work. Approvals can be revoked before consumption, and the digest can include
policy context so a changed policy invalidates the original approval.

Neither primitive bypasses the existing policy evaluator. A successful
authorization or approval must still be enforced by the trusted execution
boundary before a tool is run. The stdio and Streamable HTTP gateways use a
shared tool-call enforcement path; the HTTP bearer adapter is only a local
authentication foundation and is not OAuth/OIDC.
