# MCPGate Installation

Package name: `cain42-mcpgate-core`. CLI: `mcpgate`.

## Official GitHub distribution

The official public distribution channel is the GitHub repository and its Releases.
The latest verified release is [`v0.1.0`](https://github.com/cainstudio/cain42-mcpgate-core/releases/tag/v0.1.0).

### A. Direct GitHub installation

```bash
python3 -m venv .venv
. .venv/bin/activate
python3 -m pip install git+https://github.com/cainstudio/cain42-mcpgate-core.git@v0.1.0
mcpgate --help
```

### B. GitHub Release wheel

Download `cain42_mcpgate_core-0.1.0-py3-none-any.whl` from the release and install it
without cloning the runtime directory:

```bash
python3 -m pip install ./cain42_mcpgate_core-0.1.0-py3-none-any.whl
mcpgate --help
```

## Development checkout

For contributors only:

```bash
python3 -m pip install -e '.[yaml]'
```

Supported Python versions are 3.10–3.14, as declared by the package metadata. Release
artifacts are validated with Twine and tested in a clean Python 3.12 environment.

## Verified release checksums

The release assets and their SHA256 checksums are published in
[`SHA256SUMS.txt`](https://github.com/cainstudio/cain42-mcpgate-core/releases/download/v0.1.0/SHA256SUMS.txt).
For `v0.1.0`:

```text
4552173771733513d79080a4d525ae33f2dd0fe3d2970b94ff69ee25a9756638  cain42_mcpgate_core-0.1.0-py3-none-any.whl
ebcee523b7e69e5cbb3bbba04456c4b7491ba78fa403760688e8516a6bbadcf8  cain42_mcpgate_core-0.1.0.tar.gz
```

Verify the wheel and source distribution entries before installation:

```bash
sha256sum cain42_mcpgate_core-0.1.0-py3-none-any.whl \
  cain42_mcpgate_core-0.1.0.tar.gz
```

Useful commands:

```bash
mcpgate validate --policy policies/examples/default-deny.json
mcpgate check --policy policies/examples/default-deny.json \
  --tool read_file --args '{"path":"/workspace/README.md"}'
mcpgate demo
```

The package has no mandatory runtime dependencies. YAML policies require the optional `PyYAML` extra.
