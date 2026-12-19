# MCPGate Release Report

## Verified result

- Repository tests: **25 passed**.
- Demo: one allowed request, two denied requests, three JSONL receipts.
- Default-deny policy: validated.
- Protected `.env` path: denied before the broad workspace allow rule.
- Wheel and source distribution: built successfully.
- Clean wheel installation and CLI execution outside the repository: verified on Python 3.12.
- Published v0.1.0 wheel and source distribution passed SHA256 verification and Twine
  metadata validation.
- Real terminal transcript: `assets/mcpgate-demo.terminal`.
- Real GIF: `assets/mcpgate-demo.gif`, 1280x620, approximately 117 KB.
- Markdown local links, JSON, YAML, and Git diff checks: passed.

## Publication state

GitHub Release `v0.1.0` is published with the wheel, source distribution, SBOM, and
`SHA256SUMS.txt`. Existing tags, commits, and release evidence were preserved. PyPI is
not used.

## Remaining actions

1. Push the migration commit to `main`.
2. Run the new workflow for each future published final GitHub Release.
