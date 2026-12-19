# Historical PyPI Trusted Publishing Record

This document is preserved as release evidence. PyPI is not an official distribution
channel for MCPGate, and no action from this document is required.

MCPGate uses PyPI Trusted Publishing through GitHub Actions OIDC. The workflow does not read or store a PyPI API token.

## Verified package identity

| Field | Value |
|---|---|
| Distribution | `cain42-mcpgate-core` |
| Current package version | `0.1.0` |
| GitHub owner | `cainstudio` |
| GitHub repository | `cain42-mcpgate-core` |
| Workflow file | `.github/workflows/release.yml` |
| GitHub environment | `pypi` |
| Production publish trigger | Final version tag such as `v0.1.0`, or manual dispatch naming that existing tag |
| Prerelease behavior | Tags containing `-` are rejected by the publish jobs |

The repository tag `v0.1.0-rc1` remains unchanged. PyPI currently returns HTTP 404 for this distribution, so the project is not registered there yet.

The owner has confirmed that the `pypi` GitHub environment already exists. Its
protection rules are intentionally not modified by this change. Repository Actions
permissions require authenticated GitHub access and could not be independently read
from this environment.

## Required owner action

The owner must complete these steps while authenticated to the intended PyPI account:

1. Open <https://pypi.org/manage/account/publishing/>.
2. Choose **Add a new pending publisher** because the project does not yet exist.
3. Enter:
   * **PyPI project name:** `cain42-mcpgate-core`
   * **Owner:** `cainstudio`
   * **Repository name:** `cain42-mcpgate-core`
   * **Workflow name:** `release.yml`
   * **Environment name:** `pypi`
4. Confirm that the existing `pypi` environment requires the intended owner approval.
   Do not rename it, recreate it, or add secrets.
5. Review the workflow and branch/tag protection before creating a production tag.

For a new project, PyPI's pending publisher registration is the supported way to bind the first upload to this GitHub identity. The first successful final-tag workflow run will create the project under this trusted publisher.

## Security properties

* The build and test job has only `contents: read`.
* Only the dedicated `publish` job has `id-token: write`.
* Publishing is not available to pull requests, branches, prerelease tags, or reusable workflows.
* Manual dispatch accepts an explicit final tag, checks out that immutable tag, and verifies its version and ancestry before building.
* Release-tag validation fetches `origin/main` without a shallow boundary, compares the resolved tag commit with checked-out `HEAD`, and emits the validated tag, commit, version, and main SHA.
* The publish job receives only validated artifacts from the build job.
* Third-party actions are pinned to immutable commit SHAs.
* No `PYPI_API_TOKEN`, username, password, or OIDC token is written to logs or files.
* The `pypi` environment is the human approval boundary.

## Verification status

The workflow can be syntax- and locally-validated, but OIDC authorization cannot be verified from this environment. It requires the owner to register the pending publisher and run a final-tag workflow with the `pypi` environment approval. Do not call PyPI authentication verified until that hosted run succeeds and the project metadata is visible on PyPI.

## Troubleshooting

* **“Trusted publisher not found”:** compare the PyPI pending publisher fields
  character-for-character with owner `cainstudio`, repository `cain42-mcpgate-core`,
  workflow `release.yml`, and environment `pypi`.
* **The publish job is skipped:** only a final tag such as `v0.1.0` is eligible.
  Tags containing `-`, branches, and pull requests are intentionally excluded. For
  the already-existing `v0.1.0`, use **Run workflow** and enter `v0.1.0`.
* **The environment waits for approval:** approve the existing `pypi` environment
  deployment in GitHub; do not bypass or replace its protection rules.
* **Version mismatch:** the tag without its leading `v` must equal
  `[project].version` in `pyproject.toml`.
* **PyPI reports a duplicate file:** do not rerun with a changed artifact under the
  same version. Create a correctly versioned release after human approval.

## Fallback policy

No permanent API token is necessary for the preferred path. If PyPI Trusted Publishing is unavailable, stop and obtain explicit owner approval before using a project-scoped token stored only as the GitHub environment secret `PYPI_API_TOKEN`. Never paste a token into chat, source, workflow YAML, files, or logs.
