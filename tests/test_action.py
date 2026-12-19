from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_composite_action_declares_contract_and_fail_closed_behavior():
    text = (ROOT / "action.yml").read_text(encoding="utf-8")
    assert "using: composite" in text
    assert "policy:" in text
    assert "request:" in text
    assert "receipts:" in text
    assert "failing closed" in text
    assert "github.action_path" in text
    assert "MCPGate policy path must remain inside the workspace" in text


def test_consumer_fixture_uses_read_only_permissions_and_pinned_checkout():
    text = (ROOT / "examples/github-actions/consumer-workflow.yml").read_text(encoding="utf-8")
    assert "contents: read" in text
    assert "actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683" in text
    assert "cainstudio/cain42-mcpgate-core@main" in text


def test_demo_gif_is_a_real_animation():
    data = (ROOT / "assets/mcpgate-demo.gif").read_bytes()
    assert data[:6] in {b"GIF87a", b"GIF89a"}
    assert int.from_bytes(data[6:8], "little") >= 800
    assert int.from_bytes(data[8:10], "little") >= 400
    assert data.count(b"\x2c") >= 3
