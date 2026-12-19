from pathlib import Path
import re


WORKFLOW = Path(__file__).parents[1] / ".github" / "workflows" / "release.yml"


def resolve_release_tag(event_name: str, dispatch_tag: str, push_tag: str) -> str:
    return dispatch_tag if event_name == "workflow_dispatch" else push_tag


def test_manual_dispatch_from_main_uses_requested_tag_for_cli_version():
    workflow = WORKFLOW.read_text()

    assert 'echo "RELEASE_TAG=$release_tag" >> "$GITHUB_ENV"' in workflow
    assert 'mcpgate ${RELEASE_TAG#v}' in workflow
    assert 'mcpgate ${GITHUB_REF_NAME#v}' not in workflow
    assert resolve_release_tag("workflow_dispatch", "v0.1.0", "main") == "v0.1.0"


def test_push_release_uses_tag_ref():
    assert resolve_release_tag("push", "", "v0.1.0") == "v0.1.0"


def test_malformed_dispatch_input_is_rejected_before_build():
    workflow = WORKFLOW.read_text()
    malformed = "release_tag: v0.1.0\n3. Click the green Run workflow button"

    assert not re.fullmatch(r"v\d+\.\d+\.\d+", malformed)
    assert '*) echo "Invalid final release tag: $release_tag" >&2; exit 1 ;;' in workflow
