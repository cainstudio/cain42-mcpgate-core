# Release process

1. Run unit, CLI, policy, receipt, packaging, documentation, asset, and security checks.
2. Build both wheel and source distribution in a clean environment.
3. Review license, dependency provenance, history, and distribution contents.
4. Obtain explicit owner and legal approval.
5. Create a reviewed immutable tag and GitHub Release.
6. Let `.github/workflows/release.yml` run tests, build the wheel and source distribution,
   validate them with Twine, generate `SHA256SUMS.txt`, and attach missing assets.

GitHub Releases are the official public distribution channel. No PyPI credentials, OIDC
configuration, or external package registry account is required.
