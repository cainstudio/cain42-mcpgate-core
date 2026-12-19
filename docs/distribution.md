# Distribution

GitHub Releases are the currently verified public distribution channel. The
`v0.1.0` wheel and source distribution are available at
<https://github.com/cainstudio/cain42-mcpgate-core/releases/tag/v0.1.0>.
The published `v0.2.0-rc1` prerelease contains the prior evolution snapshot;
the current `evolution/mcp-gateway` branch has not been published as a new
release.

## Anaconda.org

The repository contains a `recipe/meta.yaml` Conda recipe. A maintainer must
create or authorize an Anaconda.org account/channel, then add the
`ANACONDA_ORG_TOKEN` GitHub Actions secret with `api:write` scope and the
`ANACONDA_ORG_CHANNEL` repository variable. The token must never be placed in
source, logs, or chat. The distribution workflow is manual and its `publish`
input must be explicitly enabled.

After publication, installation is:

```bash
conda create -n mcpgate -c <channel> cain42-mcpgate-core
conda activate mcpgate
mcpgate --version
```

The Anaconda upload action can also publish the wheel. It is not treated as
verified until an independent clean-environment installation succeeds.

## Cloudsmith

Cloudsmith publication requires a maintainer-created public Python repository
and either a configured OIDC service account or a narrowly scoped
`CLOUDSMITH_API_KEY`. OIDC is preferred. Set repository variables
`CLOUDSMITH_ORG`, `CLOUDSMITH_REPOSITORY`, and `CLOUDSMITH_SERVICE_SLUG`, then
run the manual distribution workflow with `publish=true`. Do not guess a
workspace or repository name.

The expected public index is:

```text
https://dl.cloudsmith.io/public/<workspace>/<repository>/python/simple/
```

After publication, install in a clean environment with:

```bash
python -m pip install --index-url https://dl.cloudsmith.io/public/<workspace>/<repository>/python/simple/ cain42-mcpgate-core==<version>
```

The repository is not a verified Cloudsmith source until both the wheel and
source distribution are publicly reachable and this clean installation passes.

## Release qualification

Release builds use the tagged source, `python -m build`, `twine check`, the
full test suite, clean wheel installation, CLI smoke tests, and SHA-256
checksum generation. No stable release is implied by a successful development
branch build. The current branch is release-candidate material only because
OAuth/OIDC, full MCP conformance, production deployment, and independent
security audit remain incomplete.
