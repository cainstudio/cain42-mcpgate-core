# MCPGate Installation

## Local release candidate

The package is not published to PyPI in this campaign. Install locally:

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install -e .
mcpgate --help
```

Supported Python versions are declared as `>=3.10`; the candidate was tested on the current local Python 3.14 environment. A release requires a clean matrix run on Python 3.10–3.14.

Useful commands:

```bash
mcpgate validate --policy policies/examples/default-deny.json
mcpgate check --policy policies/examples/default-deny.json \
  --tool read_file --args '{"path":"/workspace/README.md"}'
mcpgate demo
```

The package has no mandatory runtime dependencies. YAML policies require the optional `PyYAML` extra.
