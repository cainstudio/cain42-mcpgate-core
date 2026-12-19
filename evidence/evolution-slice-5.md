# Evolution Slice 5: Public Product Qualification

## Verdict

`MCPGATE_PUBLIC_PRODUCT_PARTIALLY_READY`

The evolution branch is publicly documented, independently revalidated, and
safe to propose for mainline integration. It is not a stable production
release.

## Source of truth

- `main`: `52340f2b3f27c3fd559d33f9b02358739ab6845d`
- final evolution branch: `03736837073ff3acf68491703d6741aff8fde858`
- previous verified approval implementation: `813025b854214319d9a930fe477593019e5256ef`
- `main` is an ancestor of the evolution branch; the proposed integration is
  a fast-forward with no merge conflicts.
- Existing tags and releases were not changed.

## Verification

```text
PYTHONPATH=src pytest -q
41 passed, 1 skipped

PYTHONPATH=src .venv-sdk/bin/pytest -q
45 passed

Python 3.12 core container: 41 passed, 1 skipped
Python 3.13 core container: 41 passed, 1 skipped

.venv-sdk/bin/python -m build --sdist --wheel --outdir /tmp/mcpgate-final-dist
.venv-sdk/bin/python -m twine check /tmp/mcpgate-final-dist/*
PASSED
```

Final branch artifacts:

- `cain42_mcpgate_core-0.2.0rc1-py3-none-any.whl`
  SHA-256 `ba5071ac97dd52fe53a806c1171d5e6883e746c9414eb336079df93e70660588`
- `cain42_mcpgate_core-0.2.0rc1.tar.gz`
  SHA-256 `9ceda1fd2001fd39bc72c7ef725bb32aa870287dd4f3f7aa95cc62d5ca7f218b`

Clean wheel and source-distribution installations passed CLI version,
policy-validation, deny, and demo smoke checks.

## Public CI

The latest evolution-branch CI run completed successfully:

<https://github.com/cainstudio/cain42-mcpgate-core/actions/runs/50527457513>

Earlier failures were caused by the core matrix importing `anyio` before
skipping the optional MCP SDK tests. The import order was corrected; the
subsequent Python matrix and SDK jobs passed.

## Release and integration status

The published `v0.1.0` stable release and `v0.2.0-rc1` prerelease remain
unchanged. No `v0.2.0-rc2` or stable release was published because the
package version remains `0.2.0rc1`, the evolution branch is not yet mainline,
and production qualification gates remain incomplete.

The branch is ready for a normal protected-process fast-forward or pull
request into `main`. It was not merged directly.

## Remaining limitations

OAuth/OIDC, a public approver control plane, shared multi-node approval
storage, full MCP conformance, cancellation propagation, long-lived event
resumption, production container qualification, and independent third-party
security audit remain incomplete.

