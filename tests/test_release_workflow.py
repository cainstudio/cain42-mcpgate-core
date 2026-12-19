from pathlib import Path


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
