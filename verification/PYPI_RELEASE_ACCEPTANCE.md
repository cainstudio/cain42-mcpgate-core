# PyPI Release Acceptance

## Result

**REPAIRED_BUILD_NOT_PUBLISHED**

The repository-side failure is understood and regression-covered. The exact
PyPI project remains unpublished, so this is not a production release.

## Acceptance matrix

| Check | Result | Evidence |
|---|---|---|
| Failure root cause identified | PASS | Run `50488490318`, `Verify release tag` |
| First failure was packaging | FAIL | It was malformed manual-dispatch input |
| Immutable `v0.1.0` preserved | PASS | Commit `810f1bfe1966bd1199f985aa80210a163393d97b` |
| Current `main` test suite | PASS | `22 passed` |
| Immutable `v0.1.0` source test suite | PASS | `19 passed` |
| Wheel and sdist build | PASS | Exact `v0.1.0` tag source |
| Twine metadata check | PASS | Both artifacts passed |
| Clean wheel install | PASS | Temporary virtual environment |
| CLI version | PASS | `mcpgate 0.1.0` |
| ALLOW behavior | PASS | Safe `read_file` request |
| Explicit DENY behavior | PASS | `shell` request, exit `2` |
| Default-deny behavior | PASS | Unknown tool, exit `2` |
| Malformed request handling | PASS | Rejected, exit `1` |
| JSONL receipts | PASS | Demo generated 3 receipts |
| PyPI project exists | FAIL | Official API returned HTTP 404 |
| PyPI `0.1.0` exists | FAIL | Official API returned HTTP 404 |
| OIDC publish authentication | UNKNOWN | No publish job executed |
| PyPI provenance | UNAVAILABLE | No artifact was uploaded |

## Artifact evidence

Independent local rebuild from immutable `v0.1.0`:

- `cain42_mcpgate_core-0.1.0-py3-none-any.whl`
  - SHA-256: `5e6a698e319f410ab281e09455cb7a6ac3efee178a6a5fb041d91d6fc33d57ec`
- `cain42_mcpgate_core-0.1.0.tar.gz`
  - SHA-256: `590844f22c4bba33d494cf587aa1911a6dfdb84adc53322c8e38fc9ec4f81b4c`

The artifacts contain the `mcpgate` package, CLI entry point, license, and
metadata. No credential-pattern matches were found.

## Required publication action

An administrator with sufficient repository Actions permission must open:

https://github.com/cainstudio/cain42-mcpgate-core/actions/workflows/release.yml

Run the workflow on `main` with the input value exactly:

```text
v0.1.0
```

Do not paste labels, instructions, or surrounding text into the input. The
workflow will validate the immutable tag, package version, and `main`
ancestry before publishing. If the protected `pypi` environment pauses the
job, an authorized reviewer must approve it.

