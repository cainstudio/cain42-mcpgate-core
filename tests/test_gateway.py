import json
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_gateway_forwards_allowed_calls_and_blocks_denied_calls(tmp_path):
    policy = tmp_path / "policy.json"
    policy.write_text(json.dumps({
        "name": "gateway-test",
        "default": "deny",
        "rules": [{"id": "read", "tool": "read_file", "action": "allow"}],
    }))
    seen = tmp_path / "seen.jsonl"
    server = tmp_path / "server.py"
    server.write_text(
        "import json, sys\n"
        f"seen = open({str(seen)!r}, 'a', encoding='utf-8')\n"
        "for line in sys.stdin:\n"
        "    msg = json.loads(line)\n"
        "    if msg.get('method') == 'tools/call':\n"
        "        seen.write(json.dumps(msg) + '\\n'); seen.flush()\n"
        "    if 'id' in msg:\n"
        "        print(json.dumps({'jsonrpc': '2.0', 'id': msg['id'], 'result': {'ok': True}}), flush=True)\n"
    )
    messages = "\n".join([
        json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
        json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                    "params": {"name": "read_file", "arguments": {"path": "a"}}}),
        json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                    "params": {"name": "shell", "arguments": {"command": "id"}}}),
        "",
    ])
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    result = subprocess.run(
        [sys.executable, "-m", "mcpgate", "gateway", "--policy", str(policy), "--",
         sys.executable, str(server)],
        input=messages,
        text=True,
        capture_output=True,
        env=env,
        check=False,
    )
    assert result.returncode == 0
    output = [json.loads(line) for line in result.stdout.splitlines()]
    assert {item.get("id") for item in output} >= {1, 2, 3}
    denied = next(item for item in output if item.get("id") == 3)
    assert denied["error"]["code"] == -32001
    assert [json.loads(line)["params"]["name"] for line in seen.read_text().splitlines()] == ["read_file"]
