# Release Test Dependency Installation Acceptance

## Verdict

**RELEASE_TEST_DEPENDENCIES_REPAIRED_READY_FOR_ADMIN_DISPATCH**

| Check | Result |
|---|---|
| Hosted failure reproduced | PASS |
| Root cause identified | PASS |
| `pluggy` installed by corrected sequence | PASS |
| Acceptance tests preserved | PASS |
| Current main tests | PASS — 24 passed |
| Immutable `v0.1.0` tests | PASS — 19 passed |
| Wheel and sdist build | PASS |
| Twine validation | PASS |
| Clean CLI installation | PASS |
| ALLOW/DENY/default-deny | PASS |
| Malformed request rejection | PASS |
| JSONL receipts | PASS |
| Artifact upload/download names match | PASS |
| OIDC permission scope preserved | PASS |
| Permanent PyPI token introduced | PASS — none |
| Account-side PyPI publisher registration | UNKNOWN |
| Production publication | PENDING |

## Administrator action

Run the workflow from `main`:

https://github.com/cainstudio/cain42-mcpgate-core/actions/workflows/release.yml

Use the exact input:

```text
v0.1.0
```

Then verify the hosted build, approve the protected `pypi` environment if
required, and confirm the OIDC publishing job. Do not modify the existing tag.

