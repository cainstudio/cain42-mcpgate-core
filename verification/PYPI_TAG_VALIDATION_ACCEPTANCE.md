# PyPI Tag Validation Acceptance

## Verdict

**TAG_VALIDATION_REPAIRED_READY_FOR_ADMIN_DISPATCH**

## Checklist

| Check | Result |
|---|---|
| Exact failure command identified | PASS |
| Failure reproduced independently | PASS |
| Root cause confirmed as shallow ancestry fetch | PASS |
| Existing `v0.1.0` preserved | PASS |
| Repair committed to `main` | PASS |
| Regression tests | PASS — 23 current-main tests |
| Immutable-tag tests | PASS — 19 tests |
| Repaired tag validation | PASS |
| Wheel and sdist build | PASS |
| Twine validation | PASS |
| Clean wheel installation | PASS |
| CLI behavior | PASS |
| ALLOW/DENY/default-deny behavior | PASS |
| Malformed request rejection | PASS |
| JSONL receipts | PASS |
| Artifact transfer configuration | PASS — matching `python-distributions` upload/download |
| OIDC permission scope | PASS — publish job only |
| Permanent PyPI token required | PASS — no token configured |
| Account-side PyPI publisher registration | UNKNOWN |
| Production publication | PENDING |

## Administrator action

Open:

https://github.com/cainstudio/cain42-mcpgate-core/actions/workflows/release.yml

Run the workflow on `main` with the input exactly:

```text
v0.1.0
```

Then verify the build job, approve the protected `pypi` environment if paused,
and confirm the OIDC publish job succeeds. Do not alter `v0.1.0`.

