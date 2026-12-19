# MCPGate 0.1.0 Independent PyPI Verification

**Final verdict: NOT VERIFIED**

The GitHub production release exists, but `cain42-mcpgate-core` and version `0.1.0`
are not present on PyPI. Both official PyPI JSON endpoints returned HTTP 404:

* <https://pypi.org/pypi/cain42-mcpgate-core/json>
* <https://pypi.org/pypi/cain42-mcpgate-core/0.1.0/json>

## GitHub identity

* Repository: <https://github.com/cainstudio/cain42-mcpgate-core>
* Tag: `v0.1.0`
* Tagged commit: `810f1bfe1966bd1199f985aa80210a163393d97b`
* Release: <https://github.com/cainstudio/cain42-mcpgate-core/releases/tag/v0.1.0>
* Release published: `2026-12-19T11:52:12Z`

The GitHub release assets match the recorded `SHA256SUMS.txt` values:

| Artifact | Size | SHA-256 |
|---|---:|---|
| `cain42_mcpgate_core-0.1.0-py3-none-any.whl` | 14,159 | `4552173771733513d79080a4d525ae33f2dd0fe3d2970b94ff69ee25a9756638` |
| `cain42_mcpgate_core-0.1.0.tar.gz` | 14,013 | `ebcee523b7e69e5cbb3bbba04456c4b7491ba78fa403760688e8516a6bbadcf8` |
| `SBOM.spdx.json` | 1,186 | `8566536c9bee28daafb40f42e59b88a52a1552b29752c6892bdfc511a7c14e52` |

## GitHub Actions evidence

No qualifying production publish run was found. The only observed release workflow
run was:

* Run: <https://github.com/cainstudio/cain42-mcpgate-core/actions/runs/50488490318>
* ID: `50488490318`
* Event: `workflow_dispatch`
* Source SHA: `e1e55a9bca3cd7c60685f2319400480448ab202f`
* Build job: failed
* PyPI publish job: skipped

This run did not use the immutable `v0.1.0` source commit and did not authenticate to
PyPI. OIDC is therefore **UNKNOWN**, and PyPI provenance is **UNAVAILABLE**.

## Package inspection

The GitHub release wheel and source distribution contain the expected `mcpgate`
modules, CLI entry point, license, metadata, and tests. Metadata reports:

* Name: `cain42-mcpgate-core`
* Version: `0.1.0`
* Python: `>=3.10`
* License: Apache-2.0
* Entry point: `mcpgate = mcpgate.cli:main`

No secrets or unexpected private files were observed. The released README still
contains release-candidate and “not published to PyPI” wording, which is a
documentation limitation.

## Installation and functionality

Fresh-environment command:

```text
python -m pip install cain42-mcpgate-core==0.1.0
```

Result: **FAIL**, exit code `1`; PyPI returned no matching distribution.

Because the exact PyPI package could not be installed, no PyPI CLI, ALLOW/DENY, or
JSONL-receipt result is claimed.

## Verdicts

| Check | Status |
|---|---|
| PYPI PROJECT EXISTS | FAIL |
| VERSION 0.1.0 PUBLISHED | FAIL |
| GITHUB RELEASE IDENTITY | VERIFIED |
| GITHUB ACTIONS PUBLISH JOB | NOT FOUND |
| OIDC TRUSTED PUBLISHING | UNKNOWN |
| PYPI PROVENANCE | UNAVAILABLE |
| ARTIFACT HASH MATCH | PASS |
| CLEAN PYPI INSTALL | FAIL |
| CLI FUNCTIONALITY | FAIL |
| ALLOW/DENY FUNCTIONALITY | FAIL |
| JSONL RECEIPTS | FAIL |
| PACKAGE SECURITY REVIEW | PASS |

**Final release verdict: NOT VERIFIED**
