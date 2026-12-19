# Release security review

Review date: 2026-12-19  
Reviewer role: security and release engineering  
Review target: `4dd12afc8637643c3c102c5830c62c17a2787e4a`

## Verified controls

- Default policy action is deny.
- Rules are ordered and first-match.
- Protected `.env*` paths are denied before the workspace read rule in the demo policy.
- The proxy does not forward denied or approval-required tool calls.
- GitHub workflows request `contents: read`.
- Third-party workflow actions are pinned to full commit SHAs.
- The reusable Action validates policy and receipt paths remain inside the workspace.
- No secrets, private keys, credentials, or protected CAIN research identifiers were
  found in the distributed source or built package review.

## Boundary limitations

MCPGate only evaluates requests routed through its CLI or local proxy. It does not secure
an alternate tool path, compromised host/runtime, malicious tool implementation, or
data leakage through an explicitly allowed operation. Receipts are local JSONL evidence,
not immutable storage or external attestation.

## Protected-IP review

The reviewed release contains no RSI-X, HEARTFORGE, CRYPTON, private dataset, internal
evaluator, invention engine, recursive-improvement engine, credential, or private
infrastructure implementation. This review does not authorize publication of any
separate private research repository.

## Open findings

1. Hosted external-consumer Action verification is still required.
2. Python 3.10–3.14 hosted matrix verification is still required.
3. Human legal review remains required for ownership, attribution, and release approval.

This document is a technical security review, not a penetration test or legal opinion.
