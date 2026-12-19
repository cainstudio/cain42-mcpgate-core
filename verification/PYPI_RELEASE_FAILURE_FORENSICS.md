# PyPI Release Failure Forensics

## Scope

This report covers failed workflow run
`50488490318` for `v0.1.0`. No tag, release, package, or PyPI state was
modified during the investigation.

## Root cause

The first genuine failure was the `Verify release tag` step in build job
`155785738787`. The workflow was manually dispatched from `main`, so it used
the `release_tag` input. The input contained additional instructions instead
of only the tag:

```text
release_tag: v0.1.0
3. Click the green Run workflow bu
```

The workflow correctly rejected this value with:

```text
Invalid final release tag: release_tag: v0.1.0
3. Click the green Run workflow bu
Process completed with exit code 1.
```

The job failed before package installation, tests, artifact generation, or
PyPI authentication. The publish job
`155785804926` was skipped because it has `needs: build`.

Evidence:

- Run: https://github.com/cainstudio/cain42-mcpgate-core/actions/runs/50488490318
- Build job: https://github.com/cainstudio/cain42-mcpgate-core/actions/runs/50488490318/job/155785738787
- Publish job: https://github.com/cainstudio/cain42-mcpgate-core/actions/runs/50488490318/job/155785804926
- Run source SHA: `e1e55a9bca3cd7c60685f2319400480448ab202f`
- Build conclusion: `failure`
- Publish conclusion: `skipped`

## Repair and regression coverage

No package or workflow defect caused this failure. The safe repair is to
dispatch with the exact input `v0.1.0`, with no surrounding text. The workflow
continues to validate the tag, version, immutable checkout, and `main`
ancestry before building.

Regression coverage was added for the malformed input and pushed to `main`:

- Commit: `724d9aa9e61ba18f88121d58befb3fa5005495d1`
- Test file: `tests/test_release_workflow.py`
- Test result: `22 passed`

The existing workflow fix remains present: installed CLI verification uses
`RELEASE_TAG#v`, not `GITHUB_REF_NAME#v`.

## Immutable release identity

- `v0.1.0` resolves to commit `810f1bfe1966bd1199f985aa80210a163393d97b`
- `v0.1.0-rc1` resolves to commit `4dd12afc8637643c3c102c5830c62c17a2787e4a`
- Neither tag was moved, deleted, or overwritten.

## Local acceptance on the immutable tag

The exact `v0.1.0` source was archived and built outside the working tree.

- Current `main` test suite: `22 passed`
- Immutable `v0.1.0` source test suite: `19 passed`
- `python -m build --sdist --wheel`: passed
- `python -m twine check dist/*`: passed
- Clean wheel installation: passed
- Installed CLI: `mcpgate --version` returned `mcpgate 0.1.0`
- Demo: passed with 3 JSONL receipts
- Synthetic allow: passed, exit `0`
- Explicit shell deny: passed, exit `2`
- Default-deny unknown tool: passed, exit `2`
- Malformed JSON request: rejected, exit `1`
- Diff and credential-pattern checks: passed

Local artifact hashes from this independent rebuild:

| Artifact | SHA-256 |
|---|---|
| `cain42_mcpgate_core-0.1.0-py3-none-any.whl` | `5e6a698e319f410ab281e09455cb7a6ac3efee178a6a5fb041d91d6fc33d57ec` |
| `cain42_mcpgate_core-0.1.0.tar.gz` | `590844f22c4bba33d494cf587aa1911a6dfdb84adc53322c8e38fc9ec4f81b4c` |

These are local rebuild hashes and are not asserted to equal the historical
GitHub Release assets.

## Recovery status

The repository-side build path is repaired and locally accepted. Production
publication has not occurred. A repository administrator must run
`release.yml` from `main` with `release_tag` set exactly to `v0.1.0`, then
approve the protected `pypi` environment if prompted.

No OIDC authentication occurred in the failed run, and no permanent PyPI
token was used.

