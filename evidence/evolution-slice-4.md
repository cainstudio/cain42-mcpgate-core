# Evolution Slice 4: End-to-End Approval Enforcement

## Result

`EVOLUTION_SLICE_4_VERIFIED`

Approval-required execution is now enforced at the shared `enforce_tool_call`
boundary used by the stdio and Streamable HTTP gateways.

## Lifecycle

The durable approval state machine is:

`PENDING -> APPROVED -> EXECUTING -> EXECUTED`

The fail-closed terminal alternatives are `DENIED`, `EXPIRED`, `REVOKED`, and
`FAILED`. A request without an approval creates a server-side approval record
and cannot reach the upstream process. Approval claims are atomic in SQLite,
bound to tenant, requester, tool, canonical arguments, policy name/version,
rule, and a per-request execution nonce. A claim is single-use.

The gateway records a pending/approved decision receipt before forwarding and
an execution completion receipt only after the upstream response is received.

## Verification

Commands run from the repository root:

```text
PYTHONPATH=src pytest -q
41 passed, 1 skipped

PYTHONPATH=src .venv-sdk/bin/pytest -q
45 passed

python3 -m py_compile src/mcpgate/*.py tests/test_approval_gateway.py tests/test_sdk_interop.py
git diff --check
.venv-sdk/bin/python -m pip wheel . --no-deps -w /tmp/mcpgate-slice4-wheel
```

The one core skip is the existing optional-MCP-SDK skip. The SDK-enabled run
uses the declared `mcp==2.4.0` extra. The wheel build succeeded and produced
`cain42_mcpgate_core-0.2.0rc1-py3-none-any.whl` with SHA-256
`6a1759459a6dbdf08c3336d7171a461b49c483e95c067726d079969268d65466`.
`python3 -m build` was unavailable because the `build` module is not installed;
the equivalent pip wheel build was used.

## Evidence

- `tests/test_approval_gateway.py`
  - Pending HTTP approvals do not invoke upstream.
  - Authorized approval executes once and becomes `EXECUTED`.
  - Replay, argument changes, expiry, revocation, cross-tenant approvers, and
    concurrent claims fail closed.
  - stdio uses the same approval boundary and reaches upstream only after claim.
- `tests/test_sdk_interop.py::test_official_sdk_http_client_requires_and_uses_approval`
  - The official SDK receives an MCP-compatible denial and approval ID, then
    executes only after an independent approver grants the exact request.
- `src/mcpgate/approval.py`
  - Transactional state transitions and restart-safe SQLite persistence.
- `src/mcpgate/enforcement.py`
  - Shared approval claim boundary.
- `src/mcpgate/gateway.py`
  - stdio enforcement and completion handling.
- `src/mcpgate/http_gateway.py`
  - HTTP enforcement, approval administration methods, and completion receipts.

Implementation commits: `2ade4e0`, `5193753`, and `813025b`.

## Limitations

OAuth/OIDC, multi-node approval storage, signed receipts, complete MCP
conformance, cancellation propagation, and long-lived event resumption remain
incomplete. Approval administration is currently a trusted in-process API;
there is no public approver HTTP control plane.
