# Limitations

MCPGate protects only requests routed through its configured CLI proxy, stdio
gateway, or Streamable HTTP gateway. It cannot protect a tool server that
bypasses the gateway, a compromised host/runtime, prompt injection outside the
intercepted boundary, or data leakage caused by an allowed operation.

The current public open-core product has these deliberate limitations:

- OAuth 2.1, OpenID Connect, JWT validation, issuer/audience checks, and JWKS
  rotation are not implemented.
- Approval administration is a trusted in-process API; there is no public
  human approver HTTP control plane.
- SQLite approval persistence is single-node. There is no shared production
  approval database, retention service, or backup/restore workflow.
- Receipts carry an HMAC only if a key is configured. They are not public-key
  signatures, immutable audit storage, or independent execution
  attestations.
- Path rules compare text. MCPGate cannot see symbolic links, mounts or how the
  tool server resolves a relative path, and it only knows the argument names that
  a rule mentions. Tool servers must enforce their own root directory as well.
- Methods MCPGate does not know, including MCP tasks, are refused.
- Resources and prompts are allowed or denied by policy only. Elicitation, complete server-to-client event
  semantics, and full protocol conformance are not implemented.
- Client cancellation is not propagated to in-flight upstream work.
- Long-lived event delivery and resumable event streams are incomplete.
- No Docker/Kubernetes deployment, health probes, non-root image, or
  production operations runbook is qualified.
- No independent third-party security audit has been completed.
- Native LangGraph, LangChain, and OpenAI adapters are not included.

See the [threat model](threat-model.md) and
[protocol compatibility matrix](../evidence/protocol-conformance-matrix.json)
before deployment.
