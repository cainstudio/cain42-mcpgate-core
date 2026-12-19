import json, subprocess, sys, os, pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]

def run(*args, inp=None):
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT / "src")
    p = subprocess.run([sys.executable, "-m", "mcpgate", *args], input=inp, text=True, capture_output=True, env=env)
    return p


def test_cli_check_allow():
    p = run("check", "--policy", str(ROOT/"policies/examples/default-deny.json"), "--tool", "read_file", "--args", '{"path":"/workspace/README.md"}')
    assert p.returncode == 0
    data = json.loads(p.stdout)
    assert data["decision"] == "allow"


def test_cli_check_deny():
    p = run("check", "--policy", str(ROOT/"policies/examples/default-deny.json"), "--tool", "shell", "--args", '{"command":"ls"}')
    assert p.returncode == 2
    data = json.loads(p.stdout)
    assert data["decision"] == "deny"


def test_cli_proxy_blocks_denied_tool_call():
    msg = {"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"shell","arguments":{"command":"rm -rf /"}}}
    p = run("proxy", "--policy", str(ROOT/"policies/examples/default-deny.json"), inp=json.dumps(msg)+"\n")
    assert p.returncode == 0
    out = json.loads(p.stdout.strip())
    assert "error" in out
    assert out["error"]["code"] == -32001


def test_cli_proxy_allows_allowed_tool_call():
    msg = {"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"read_file","arguments":{"path":"/workspace/x.txt"}}}
    p = run("proxy", "--policy", str(ROOT/"policies/examples/default-deny.json"), inp=json.dumps(msg)+"\n")
    assert p.returncode == 0
    out = json.loads(p.stdout.strip())
    assert out["method"] == "tools/call"
