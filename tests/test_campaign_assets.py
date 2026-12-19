from pathlib import Path
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]


def test_ci_actions_are_sha_pinned():
    for path in [ROOT / ".github/workflows/ci.yml", ROOT / ".github/workflows/mcpgate-policy.yml"]:
        text = path.read_text(encoding="utf-8")
        assert "actions/checkout@11bd71901bbe5b1630ceea73d27597364c9af683" in text
        assert "@v4" not in text
        assert "@v5" not in text


def test_demo_assets_are_valid_svg():
    for path in (ROOT / "assets").glob("*.svg"):
        ET.parse(path)


def test_integration_examples_use_the_proxy():
    for name in ("claude-desktop-mcp.json", "cursor-mcp.json"):
        text = (ROOT / "examples" / name).read_text(encoding="utf-8")
        assert '"proxy"' in text
        assert "default-deny.json" in text
