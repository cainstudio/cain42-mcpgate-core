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

`ApprovalStore` provides a bounded in-process approval authority. The
`SQLiteApprovalStore` variant persists lifecycle state across process restarts
and atomically claims an approved action for one execution. States include
pending, approved, denied, expired, revoked, executing, executed, and failed.
Both variants bind the exact requester, tenant, tool arguments, policy context,
and execution nonce; reject self-approval; require an independent role-bearing
approver; and sign the approval with an HMAC key. That key belongs to the
gateway, so its holder could make an approval. To rule that out, pass
`approver_keys={("acme", "operator"): "<Ed25519 public key, base64>"}`: the
approver signs `approval_statement(approval, "operator")` with their own private
key, passes it as `approve(..., signature=...)`, and it is checked again when the
action is claimed.

After a crash, `store.executing()` lists actions whose outcome is not known.
Check what happened, then call `store.resolve(id, operator, outcome="EXECUTED")`,
`"FAILED"` or `"UNKNOWN"`. A settled approval cannot be used again. SQLite is single-node, not a
shared multi-node approval queue. Multi-approver workflows, a public approver
control plane, and shared production database support remain future work.

The stdio and Streamable HTTP gateways create a server-controlled pending
approval when policy returns `require_approval`. Pending, denied, expired,
revoked, and replayed approvals are rejected before upstream invocation.
Approved requests transition through an atomic execution claim and become
`executed` or `failed` only after the upstream response is received.

Neither primitive bypasses the existing policy evaluator. A successful
authorization or approval must still be enforced by the trusted execution
boundary before a tool is run. The stdio and Streamable HTTP gateways use a
shared tool-call enforcement path; the HTTP bearer adapter is only a local
authentication foundation and is not OAuth/OIDC.
