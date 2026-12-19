# Third-party notices

Review date: 2026-12-19

## Runtime dependencies

MCPGate Core has no mandatory runtime dependencies. The core package uses the Python
standard library.

## Optional dependency

| Component | Version constraint | License/source | Use |
|---|---|---|---|
| PyYAML | `>=6.0` | MIT, upstream PyPI/project licensing | Optional YAML policy loading |

PyYAML is not bundled or vendored. Consumers choosing YAML policies must review and
retain the dependency's own license and notices.

## Build dependencies

The build environment declares `setuptools>=68` and `wheel`. These are build-time
dependencies and are not bundled into the runtime distribution.

## GitHub Actions

The repository workflows use the following immutable action commits:

- `actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683` (v4)
- `actions/setup-python@82c7e631bb3cdc910f68e0081d67478d79c6982d` (v4)
- `actions/upload-artifact@65c4c4a1ddee5b72f698fdd19549f0f0fb45cf08` (v4)

Action licenses and upstream notices remain governed by their respective projects.
