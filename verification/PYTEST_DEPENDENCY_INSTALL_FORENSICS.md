# Release Test Dependency Installation Forensics

## Failed run

Run: https://github.com/cainstudio/cain42-mcpgate-core/actions/runs/50491265755

- Source commit: `0ac76db8339d3e2eb0681db23f3120b1afd83bf9`
- Release tag: `v0.1.0`
- Tag commit: `810f1bfe1966bd1199f985aa80210a163393d97b`
- Build job: `155794212595`
- Publish job: `155794311922`
- Tag validation: passed
- Dependency-install step: passed
- Acceptance tests: failed
- Publish job: skipped

The failing workflow command was:

```bash
python -m pip install --no-deps . pytest build twine
```

This applied `--no-deps` to every requirement in the command. Pytest was
installed without its runtime dependency `pluggy`. The next step failed with:

```text
ModuleNotFoundError: No module named 'pluggy'
```

No build artifact, OIDC authentication, or PyPI upload occurred.

## Repair

The release workflow now installs the local package without dependencies, then
installs release tooling normally:

```bash
python -m pip install --no-deps .
python -m pip install pytest build twine
python -c "import build, pluggy, pytest, twine"
```

The package has no required runtime dependencies in `pyproject.toml`; its
optional `yaml` extra remains separate. The acceptance tests were not weakened.

Repair commit:

`ca1d4ee4cd713e46641dae97b9fcb9b41af792b0`

## Reproduction and validation

Original installation condition in a clean virtual environment:

- `pytest` import: failed
- `pluggy` import: `ModuleNotFoundError`

Corrected installation in a clean virtual environment:

- `build`, `pluggy`, `pytest`, and `twine` imports: passed
- Immutable-tag test suite: `19 passed`
- Current main test suite: `24 passed`
- Wheel and sdist build: passed
- `twine check`: passed
- CLI version: `mcpgate 0.1.0`
- ALLOW exit code: `0`
- explicit DENY exit code: `2`
- default-deny exit code: `2`
- malformed request exit code: `1`
- JSONL receipts: 3 generated

Independent rebuild hashes:

| Artifact | SHA-256 |
|---|---|
| `cain42_mcpgate_core-0.1.0-py3-none-any.whl` | `734f3d92d548042de309aac0816c6690594ddd8b477003473ea8e4f8703dba57` |
| `cain42_mcpgate_core-0.1.0.tar.gz` | `61340aa33d4c85c0d4b650f00f27c4402253f25784af53906c639e3a36bcc152` |

No production dispatch was triggered after the repair.

