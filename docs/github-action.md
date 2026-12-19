# GitHub Action

`action.yml` is a reusable composite action. It installs MCPGate from the action source,
validates a workspace-relative policy, and optionally evaluates one JSON request.

Inputs:

- `policy`: required policy path relative to the workspace.
- `request`: optional JSON request.
- `receipts`: workspace-relative JSONL receipt path.

Outputs are `policy`, `decision`, and `receipts`. The action fails closed when paths are
outside the workspace, the policy cannot be loaded, or the decision is `deny` or
`require_approval`. It requests no permissions itself; consumer workflows should use
`contents: read` and pin both checkout and MCPGate to reviewed immutable references.

The action does not execute tools, merge pull requests, access secrets, or protect calls
that bypass MCPGate.
