# Release provenance

Review date: 2026-12-19  
Review role: release engineering and software supply-chain audit  
Scope: MCPGate Core `v0.1.0-rc1` source and proposed `v0.1.0` release

## Project-owned components

The `mcpgate` package, CLI, policy engine, proxy, demo, tests, documentation, policies,
examples, and SVG/GIF demo assets are maintained in this repository under the
FIRME AI CORPORATION project boundary. Their source is the public Git history beginning
with the initial open-core commit `bccfaae`.

## Distribution review

- Repository license: Apache-2.0.
- `LICENSE` is included in the sdist and wheel.
- No vendored third-party source was found.
- No private submodules, LFS pointers, credentials, or generated private research
  artifacts were found in the reviewed tree.
- The RC tag `v0.1.0-rc1` remains immutable and resolves to
  `4dd12afc8637643c3c102c5830c62c17a2787e4a`.

## Known provenance limitations

This is a technical provenance review, not a legal opinion. Copyright ownership,
employee/contractor assignment history, and any prior-license obligations require
qualified human legal review. The project does not claim external code-ownership
clearance beyond the reviewed repository and dependency metadata.
