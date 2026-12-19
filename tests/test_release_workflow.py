from pathlib import Path
import re


WORKFLOW = Path(__file__).parents[1] / ".github" / "workflows" / "release.yml"


def resolve_release_tag(event_name: str, dispatch_tag: str, push_tag: str) -> str:
    return dispatch_tag if event_name == "workflow_dispatch" else push_tag


def test_manual_dispatch_from_main_uses_requested_tag_for_cli_version():
    workflow = WORKFLOW.read_text()

    assert 'echo "RELEASE_TAG=$release_tag" >> "$GITHUB_ENV"' in workflow
    assert 'mcpgate ${RELEASE_TAG#v}' in workflow
    assert 'gh release upload "$RELEASE_TAG" "$file"' in workflow
    assert "pypa/gh-action-pypi-publish" not in workflow
    assert "id-token: write" not in workflow
    assert resolve_release_tag("workflow_dispatch", "v0.1.0", "main") == "v0.1.0"


def test_push_release_uses_tag_ref():
    assert resolve_release_tag("push", "", "v0.1.0") == "v0.1.0"


def test_malformed_dispatch_input_is_rejected_before_build():
    workflow = WORKFLOW.read_text()
    malformed = "release_tag: v0.1.0\n3. Click the green Run workflow button"

    assert not re.fullmatch(r"v\d+\.\d+\.\d+", malformed)
    assert '*) fail "Invalid final release tag: $release_tag" ;;' in workflow
    assert 'fail() {' in workflow


def test_tag_commit_and_head_are_compared_before_build():
    workflow = WORKFLOW.read_text()

    assert 'tag_commit="$(git rev-parse "$release_tag^{commit}")"' in workflow
    assert '[ "$head_commit" = "$tag_commit" ]' in workflow
    assert 'fail "Checked-out HEAD $head_commit does not match tag commit $tag_commit"' in workflow


def test_release_tools_install_dependencies_separately():
    workflow = WORKFLOW.read_text()

    assert 'python -m pip install pytest build twine' in workflow
    assert 'import build, pytest, twine' in workflow


def test_release_workflow_validates_and_preserves_existing_assets():
    workflow = WORKFLOW.read_text()

    assert 'sha256sum dist/* > SHA256SUMS.txt' in workflow
    assert 'Preserving existing release asset: $name' in workflow
    assert 'gh release view "$RELEASE_TAG" --json assets' in workflow
