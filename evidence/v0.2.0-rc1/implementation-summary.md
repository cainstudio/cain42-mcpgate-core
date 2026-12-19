# MCPGate Core v0.2.0-rc1 evidence

Source commit: `305fc47258568cfd913f51800684cfd5a9d39243`
Parent implementation commit: `719b564bddcbee6f635ac81112df2096322ed385`
Original baseline: `d71ddd8278d2fc71e75c153e7ad7237eda4a475e`

Implemented and tested:

- Trusted local `Principal`, RBAC/ABAC `Grant`, and `Authorizer` primitives.
- Tenant-bound approvals with exact argument binding.
- Independent approver role checks and requester self-approval rejection.
- HMAC approval signatures, expiration, and single-use replay protection.
- Fail-closed malformed JSON-RPC and invalid tool-argument handling.
- Offline receipt verification without importing MCPGate runtime modules.
- Receipt resealing after demo metadata enrichment.
- Conda recipe and manually gated Anaconda.org/Cloudsmith workflows.

This is not a complete MCP execution gateway. See `docs/protocol-compatibility.md`
and `limitations.md`.
