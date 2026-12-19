# PyPI Tag Validation Forensics

## Exact failure

Run `50489879614` used `.github/workflows/release.yml` at source commit
`26473d789c2fe2a7895976555acbaab2011a818`, with:

```text
DISPATCH_TAG: v0.1.0
PUSH_TAG: main
```

The runner checked out the expected source:

```text
HEAD is now at 810f1bf Finalize MCPGate v0.1.0 release notes
```

The exact failing command was:

```bash
git merge-base --is-ancestor HEAD origin/main
```

It returned exit code `1`. The command is silent on failure; the remaining
stderr was only GitHub Actions' generic `Process completed with exit code 1`.
The working directory was:

```text
/home/runner/work/cain42-mcpgate-core/cain42-mcpgate-core
```

The preceding command was:

```bash
git fetch --no-tags origin main --depth=1
```

That introduced a shallow boundary at the `origin/main` tip. After checking
out the older tagged commit, Git could not traverse from `HEAD` through the
shallow boundary to prove ancestry, even though the tag commit is genuinely
in the `main` history.

Independent reproduction in a clean repository produced:

```text
validated tag: v0.1.0
tag commit: 810f1bfe1966bd1199f985aa80210a163393d97b
metadata version: 0.1.0
git merge-base --is-ancestor HEAD origin/main
exit: 1
.git/shallow: 26473d789c2fe2a7895976555acbaab2011a818
```

The tag is annotated:

- Tag object: `91db63ad8dbab492f3bf07770bd49605067e874c`
- Peeled commit: `810f1bfe1966bd1199f985aa80210a163393d97b`

## Repair

The workflow now fetches `origin/main` without `--depth=1`, explicitly
updates `refs/remotes/origin/main`, compares the resolved tag commit with
checked-out `HEAD`, and emits diagnostics before each validation failure.

Repair commit:

`9f4d005a8251e3c0e082ca4c6d220534ab622fb7`

The existing `v0.1.0` tag and GitHub release were not changed.

## Validation

- Current main tests: `23 passed`
- Immutable `v0.1.0` tests: `19 passed`
- Repaired validation replay: passed
- Resolved tag: `v0.1.0`
- Resolved tag commit: `810f1bfe1966bd1199f985aa80210a163393d97b`
- Package version: `0.1.0`
- Main commit used for ancestry: `26473d789c2fe2a7895976555acb...` during replay
- Exact-tag build: passed
- Twine check: passed
- Clean wheel install and `mcpgate --version`: passed
- Demo and 3 JSONL receipts: passed
- ALLOW, explicit DENY, default-deny, and malformed-request checks: passed

Independent rebuild hashes:

| Artifact | SHA-256 |
|---|---|
| `cain42_mcpgate_core-0.1.0-py3-none-any.whl` | `6c2bd45f3f8c6b913614e16ba46a3bed271bc3c5eca5d93ef0b52a5ed3644b73` |
| `cain42_mcpgate_core-0.1.0.tar.gz` | `52d2868af46312673bedcdf1c9b0e3bcb676abbc0ad309f8e3eac2ba23631c77` |

No production workflow was dispatched after the repair.

