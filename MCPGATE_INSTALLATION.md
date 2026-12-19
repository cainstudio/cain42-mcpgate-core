# MCPGate Installation

Package name: `cain42-mcpgate-core`. CLI: `mcpgate`.

## Approved package release

The following is the target command for the first approved PyPI release. It must not be
used until that release exists:

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install cain42-mcpgate-core
mcpgate --help
```

## Local wheel release candidate

The package is not currently published to PyPI. Build and install the candidate without
cloning it into the runtime directory:

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install build
python3 -m build --wheel
python3 -m pip install dist/*.whl
mcpgate --help
```

## Development checkout

For contributors only:

```bash
python3 -m pip install -e '.[yaml]'
```

Supported Python versions are declared as `>=3.10`. The local candidate was tested in a
clean Python 3.14 virtual environment; a release requires a clean Python 3.10–3.14
matrix run.

Useful commands:

```bash
mcpgate validate --policy policies/examples/default-deny.json
mcpgate check --policy policies/examples/default-deny.json \
  --tool read_file --args '{"path":"/workspace/README.md"}'
mcpgate demo
```

The package has no mandatory runtime dependencies. YAML policies require the optional `PyYAML` extra.
