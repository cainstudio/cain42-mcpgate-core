# MCPGate Core release acceptance matrix

Review date: 2026-12-19  
RC1 source: `4dd12afc8637643c3c102c5830c62c17a2787e4a` (`v0.1.0-rc1`)
Current main source: `810f1bfe1966bd1199f985aa80210a163393d97b` (production source candidate `v0.1.0`)

Statuses are limited to `PASS`, `FAIL`, `BLOCKED`, `NOT TESTED`, and `NOT APPLICABLE`.
Evidence is identified by its source: local commands and artifacts are local-only;
hosted GitHub Actions runs are identified by run/job IDs; PyPI publication requires
public package metadata and file verification; production approval remains a separate
human decision and is never inferred from a passing test.

| ID | Category | Requirement | Exact command/workflow | Expected | Actual | Evidence | Status | Limitation |
|---|---|---|---|---|---|---|---|---|
| A-01 | Core | Allow rule | `pytest -q tests/test_engine.py -k allow_rule` | allow | allow | `tests/test_engine.py` | PASS | Synthetic request |
| A-02 | Core | Deny rule | `pytest -q tests/test_cli.py -k deny` | exit 2, deny | exit 2, deny | `tests/test_cli.py` | PASS | Synthetic request |
| A-03 | Core | Default deny | `pytest -q tests/test_engine.py -k default_deny` | deny | deny | `tests/test_engine.py` | PASS | — |
| A-04 | Core | Invalid configuration | Hosted consumer `invalid-policy` job | nonzero failure | exit 1; job success after assertion | Run 50483154702 | PASS | Expected failure is asserted |
| A-05 | Core | Malformed request | Hosted consumer `evaluation-error` job | nonzero failure | exit 1; job success after assertion | Run 50483154702 | PASS | Error currently emits traceback |
| A-06 | Core | Unsupported operation | `pytest -q tests/test_cli.py -k proxy` | no forwarding for denied call | JSON-RPC error, no forwarding | `tests/test_cli.py` | PASS | MCP-style subset |
| A-07 | Core | Deterministic request hash | `pytest -q tests/test_engine.py -k receipt` | stable hash field | 64-char SHA-256 | `tests/test_engine.py` | PASS | Timestamp is intentionally variable |
| B-01 | Receipts | Valid receipt generation | `mcpgate demo --receipts receipts.jsonl` | 3 JSONL records | 3 records | `MCPGATE_DEMO.md` | PASS | Local evidence |
| B-02 | Receipts | Required fields | `python3 -m json.tool` over receipt lines | required fields | present | `src/mcpgate/engine.py` | PASS | — |
| B-03 | Receipts | Decision attribution | demo and denied hosted job | correct rule/decision | verified | Artifact 17307203910 | PASS | Synthetic tool names |
| B-04 | Receipts | Integrity hash | `pytest -q tests/test_engine.py -k receipt` | SHA-256 present | present | `tests/test_engine.py` | PASS | No external attestation |
| B-05 | Receipts | Invalid receipt handling | No receipt verifier exists | explicit verifier | absent | `docs/receipts.md` | NOT TESTED | No verifier is included in v0.1.0 |
| B-06 | Receipts | Denied recording | Hosted denied job and artifact | denied receipt preserved | artifact uploaded | Artifact 17307203910 | PASS | — |
| B-07 | Receipts | Secret leakage | repository scan for credential patterns | no secrets | no release secrets found | `RELEASE_SECURITY_REVIEW.md` | PASS | Pattern scan is not proof of absence |
| C-01 | CLI | Help | `mcpgate --help` | help text | passed | clean install log | PASS | — |
| C-02 | CLI | Version | `mcpgate --version` | `mcpgate 0.1.0` | passed after version fix | `tests/test_cli.py` | PASS | RC source update |
| C-03 | CLI | Valid execution | `mcpgate validate --policy ...` | exit 0 | exit 0 | clean install log | PASS | — |
| C-04 | CLI | Invalid arguments | `mcpgate check --policy ...` without tool/request | exit 1 | exit 1 | `src/mcpgate/cli.py` | PASS | — |
| C-05 | CLI | Missing configuration | policy path absent | nonzero failure | nonzero failure | hosted invalid-path coverage | NOT TESTED | Add explicit hosted missing-path case |
| C-06 | CLI | Exit codes | `tests/test_cli.py` | 0/2/3 contract | verified | `tests/test_cli.py` | PASS | Approval execution is not performed |
| C-07 | CLI | Failure behavior | hosted evaluation-error job | fail closed | exit 1 | Run 50483154702 | PASS | Traceback formatting can improve |
| D-01 | Packaging | Wheel build | `python -m build --wheel` | build succeeds | succeeds | `/tmp/mcpgate-dist-final` | PASS | Local build |
| D-02 | Packaging | Sdist build | `python -m build --sdist` | build succeeds | succeeds | `/tmp/mcpgate-dist-final` | PASS | Local build |
| D-03 | Packaging | Package contents | inspect wheel and sdist | code/license/metadata | present | package inspection | PASS | Docs are repository assets |
| D-04 | Packaging | Dependency declaration | inspect `pyproject.toml` | no undeclared runtime deps | stdlib only; optional PyYAML | `pyproject.toml` | PASS | Build tools excluded from runtime |
| D-05 | Packaging | Clean virtualenv | fresh venv + `pip install` | install succeeds | succeeds | clean install log | PASS | Python 3.14 local |
| D-06 | Packaging | Outside source tree | run from `/tmp/mcpgate-run-final` | CLI works | works | clean demo output | PASS | — |
| D-07 | Packaging | Version consistency | metadata, `__version__`, docs | same version | 0.1.0 | source inspection | PASS | RC tag is prerelease |
| D-08 | Packaging | Undeclared local dependency | clean install with `--no-index` | no source checkout needed | passed | clean install | PASS | — |
| E-01 | Action | Valid policy | hosted allowed job | success and allow | success | Run 50483154702 | PASS | External consumer fixture |
| E-02 | Action | Denied policy | hosted denied job | decision deny, nonzero action | asserted | Job 155769413000 | PASS | Workflow job overall succeeds by assertion |
| E-03 | Action | Invalid config | hosted invalid-policy job | nonzero action | asserted | Job 155769413281 | PASS | — |
| E-04 | Action | Evaluation error | hosted evaluation-error job | distinct nonzero error | exit 1 | Job 155769413454 | PASS | CLI traceback is noisy |
| E-05 | Action | Receipt preservation | upload artifacts | artifacts available | 2 artifacts | Run artifacts | PASS | ZIP digest is GitHub artifact digest |
| E-06 | Action | Input validation | path containment implementation | reject escape | implemented | `action.yml` | PASS | Missing-path hosted case remains untested |
| E-07 | Action | Output contract | allowed/denied outputs | policy/decision/receipts | asserted in jobs | `action.yml`, workflow | PASS | — |
| E-08 | Action | External consumer | separate `cainstudio` repository branch | hosted success | success | Run 50483154702 | PASS | Fixture branch is temporary |
| E-09 | Action | Untrusted PR safety | read-only permissions and no secrets | no privileged execution | verified by workflow | consumer workflow | PASS | No hostile PR test |
| F-01 | Security | Default deny | policy and engine tests | deny fallback | pass | `tests/test_engine.py` | PASS | — |
| F-02 | Security | Path traversal | action path guards | reject outside workspace | implemented | `action.yml` | PASS | No hosted escape test |
| F-03 | Security | Secret exposure | source/artifact review | no secrets | none found | security review | PASS | Review is not legal clearance |
| F-04 | Security | Least privilege | workflow `permissions` | contents read | present | workflows | PASS | — |
| F-05 | Security | Dependency review | provenance review | identified origins | documented | `PROVENANCE.md` | PASS | Human legal review pending |
| F-06 | Security | Unsafe execution | proxy/action inspection | no tool execution | no execution | threat model | PASS | Host/runtime compromise out of scope |
| F-07 | Security | Threat model | documentation | limitations documented | documented | `MCPGATE_THREAT_MODEL.md` | PASS | — |
| G-01 | Docs | README install | inspect README command | truthful GitHub install | GitHub Release and tag commands | `README.md` | PASS | PyPI intentionally unused |
| G-02 | Docs | Quickstart | docs/link check | links resolve locally | pass | static validation | PASS | Remote links not crawled |
| G-03 | Docs | Action example | consumer fixture | complete example | present and run | `examples/github-actions` | PASS | Uses reviewed commit pin |
| G-04 | Docs | Integrations | inspect examples | limitations stated | stated | `MCPGATE_INTEGRATIONS.md` | PASS | Native adapters absent |
| G-05 | Docs | License/attribution | package and notices | Apache-2.0 and notices | present | `LICENSE`, `THIRD_PARTY_NOTICES.md` | PASS | Legal opinion not provided |
| G-06 | Docs | Release notes | inspect release files | known limitations | present | `RELEASE_NOTES.md` | PASS | — |

## Critical unresolved items

The hosted Action blocker is closed by external consumer run `50483154702`. No critical
technical failure remains in the tested scope. Production publication still requires
human legal/release approval, and the missing-path Action case should be added before a
future hardening release.

## Historical PyPI publishing evidence

The following records are preserved for audit history only. PyPI publication is not part
of the official distribution path and no PyPI credentials or OIDC configuration is
required.

| ID | Requirement | Exact command or workflow | Expected result | Evidence | Status | Known limitation |
|---|---|---|---|---|---|---|
| H-01 | Distribution identity | Inspect `pyproject.toml` | `cain42-mcpgate-core` / `0.1.0` | `pyproject.toml` | PASS | — |
| H-02 | PyPI registration state | `GET https://pypi.org/pypi/cain42-mcpgate-core/json` | Determine whether project exists | HTTP 404; project absent | PASS | New-project pending publisher flow required |
| H-03 | Trusted publisher configuration | Owner registers pending publisher | PyPI accepts owner/repository/workflow/environment identity | `PYPI_TRUSTED_PUBLISHING.md`; owner-confirmed existing `pypi` environment | BLOCKED | Requires authenticated PyPI owner action |
| H-04 | OIDC workflow | Final-tag run of `.github/workflows/release.yml` | PyPI accepts short-lived OIDC identity | No hosted run yet | BLOCKED | Cannot verify from local environment |
| H-05 | No permanent token | Inspect workflow and environment | No API-token secret required | `release.yml` | PASS | Owner must not add a token |
| H-06 | Build and metadata checks | `build`, `twine check`, installed CLI smoke test | Valid wheel/sdist and CLI | `release.yml` | NOT TESTED | Workflow implements the checks; hosted execution is pending |

The GitHub Release workflow is the active publication gate. It validates artifacts,
generates checksums, and preserves existing release assets rather than overwriting them.
