from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

from . import __version__
from .engine import evaluate, make_receipt
from .demo import run_demo
from .gateway import StdioGateway
from .http_gateway import StreamableHTTPGateway
from .identity import StaticBearerAuthenticator
from .access import Principal
from .policy import Policy

EXIT = {"allow": 0, "deny": 2, "require_approval": 3}


def _load_json_arg(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    v = value.strip()
    if v.startswith("@"):
        return json.loads(Path(v[1:]).read_text(encoding="utf-8"))
    return json.loads(v)


def cmd_check(args: argparse.Namespace) -> int:
    policy = Policy.load(args.policy)
    if args.request:
        req = _load_json_arg(args.request)
        tool = req.get("tool") or req.get("name")
        tool_args = req.get("args") or req.get("arguments") or {}
        actor = req.get("actor")
        context = req.get("context") or {}
    else:
        if not args.tool:
            print("--tool or --request is required", file=sys.stderr)
            return 1
        tool = args.tool
        tool_args = _load_json_arg(args.args)
        actor = args.actor
        context = _load_json_arg(args.context)

    if not isinstance(tool, str) or not tool:
        print("request must include a tool name", file=sys.stderr)
        return 1
    if not isinstance(tool_args, dict):
        print("args must be a JSON object", file=sys.stderr)
        return 1

    decision = evaluate(policy, tool, tool_args, actor=actor, context=context)
    receipt = make_receipt(decision, tool, tool_args, actor=actor, context=context)

    if args.receipts:
        with open(args.receipts, "a", encoding="utf-8") as f:
            f.write(json.dumps(receipt, ensure_ascii=False) + "\n")

    out = receipt if args.full else decision.to_dict()
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return EXIT[decision.decision]


def _jsonrpc_error(req_id: Any, code: int, message: str, data: Any = None) -> dict[str, Any]:
    err = {"code": code, "message": message}
    if data is not None:
        err["data"] = data
    return {"jsonrpc": "2.0", "id": req_id, "error": err}


def _proxy_error(req_id: Any, code: int, message: str) -> None:
    print(json.dumps(_jsonrpc_error(req_id, code, message), ensure_ascii=False), flush=True)


def cmd_proxy(args: argparse.Namespace) -> int:
    """Minimal stdio JSON-RPC filter for MCP-style tool calls.

    - Reads newline-delimited JSON-RPC messages from stdin.
    - For `tools/call` (or method containing "tool" and "call"), evaluates policy.
    - allow: forwards message to stdout unchanged.
    - deny/require_approval: returns JSON-RPC error response (does not forward).
    - All other messages are forwarded unchanged.

    This is a local safety filter, not a full MCP transport implementation.
    """
    policy = Policy.load(args.policy)
    for line in sys.stdin:
        line = line.rstrip("\n")
        if not line.strip():
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as exc:
            _proxy_error(None, -32700, f"Parse error: {exc.msg}")
            continue

        if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0":
            _proxy_error(msg.get("id") if isinstance(msg, dict) else None, -32600,
                         "Invalid JSON-RPC request")
            continue

        method = msg.get("method")
        if isinstance(msg, dict) and method in {"tools/call", "tool/call", "call_tool"}:
            params = msg.get("params") or {}
            if not isinstance(params, dict):
                _proxy_error(msg.get("id"), -32602, "Invalid params: expected an object")
                continue
            tool = params.get("name") or params.get("tool")
            tool_args = params.get("arguments") or params.get("args") or {}
            if not isinstance(tool, str) or not tool:
                _proxy_error(msg.get("id"), -32602, "Invalid params: tool name is required")
                continue
            if not isinstance(tool_args, dict):
                _proxy_error(msg.get("id"), -32602, "Invalid params: arguments must be an object")
                continue
            actor = (msg.get("meta") or {}).get("actor") if isinstance(msg.get("meta"), dict) else None
            decision = evaluate(policy, tool, tool_args, actor=actor, context={"method": method})
            receipt = make_receipt(decision, tool, tool_args, actor=actor, context={"method": method})
            if args.receipts:
                with open(args.receipts, "a", encoding="utf-8") as f:
                    f.write(json.dumps(receipt, ensure_ascii=False) + "\n")
            if decision.decision == "allow":
                print(json.dumps(msg, ensure_ascii=False), flush=True)
            else:
                print(json.dumps(_jsonrpc_error(msg.get("id"), -32001, f"MCPGate {decision.decision}: {decision.reason}", receipt["decision"]), ensure_ascii=False), flush=True)
        else:
            print(json.dumps(msg, ensure_ascii=False) if isinstance(msg, dict) else line, flush=True)
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    policy = Policy.load(args.policy)
    print(json.dumps({"valid": True, "name": policy.name, "version": policy.version,
                      "default": policy.default, "rules": len(policy.rules),
                      "source": policy.source}, indent=2))
    return 0


def cmd_gateway(args: argparse.Namespace) -> int:
    upstream = list(args.upstream)
    if upstream and upstream[0] == "--":
        upstream = upstream[1:]
    if not upstream:
        print("an upstream command is required after --", file=sys.stderr)
        return 1
    return StdioGateway(
        Policy.load(args.policy),
        upstream,
        receipts_path=args.receipts,
    ).run()


def cmd_http(args: argparse.Namespace) -> int:
    upstream = list(args.upstream)
    if upstream and upstream[0] == "--":
        upstream = upstream[1:]
    if not upstream:
        print("an upstream command is required after --", file=sys.stderr)
        return 1
    if not args.bearer_token:
        print("--bearer-token is required; HTTP ingress fails closed by default", file=sys.stderr)
        return 1
    gateway = StreamableHTTPGateway(
        Policy.load(args.policy),
        upstream,
        host=args.host,
        port=args.port,
        authenticator=StaticBearerAuthenticator(
            args.bearer_token,
            Principal(args.subject, tenant=args.tenant, roles=frozenset(args.role)),
        ),
        receipts_path=args.receipts,
    )
    print(f"listening on http://{args.host}:{gateway.server_address[1]}/mcp", flush=True)
    gateway.serve_forever()
    return 0


def cmd_demo(args: argparse.Namespace) -> int:
    receipts = run_demo(args.policy, receipts_path=args.receipts, stream=sys.stdout)
    return 0 if all(item["decision"]["decision"] in {"allow", "deny"} for item in receipts) else 1


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="mcpgate", description="CAIN-42 MCPGate Core: default-deny policy enforcement for agent tool calls.")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    c = sub.add_parser("check", help="Evaluate a single tool call against a policy")
    c.add_argument("--policy", required=True, help="Path to policy file (.json or .yaml)")
    c.add_argument("--tool", help="Tool name")
    c.add_argument("--args", help='Tool args as JSON or @file.json')
    c.add_argument("--request", help='Request JSON or @file.json (keys: tool/name, args/arguments, actor, context)')
    c.add_argument("--actor", help="Actor identity (optional)")
    c.add_argument("--context", help="Context JSON or @file.json")
    c.add_argument("--receipts", help="Append JSONL decision receipts to this file")
    c.add_argument("--full", action="store_true", help="Print full receipt instead of decision only")
    c.set_defaults(func=cmd_check)

    px = sub.add_parser("proxy", help="Filter MCP JSON-RPC tool/call messages from stdin")
    px.add_argument("--policy", required=True, help="Path to policy file (.json or .yaml)")
    px.add_argument("--receipts", help="Append JSONL decision receipts to this file")
    px.set_defaults(func=cmd_proxy)

    gw = sub.add_parser("gateway", help="Mediate JSON-RPC stdio traffic to an upstream MCP server")
    gw.add_argument("--policy", required=True, help="Path to policy file (.json or .yaml)")
    gw.add_argument("--receipts", help="Append decision receipts to this file")
    gw.add_argument("upstream", nargs=argparse.REMAINDER,
                     help="Upstream command, preceded by -- (for example: -- python server.py)")
    gw.set_defaults(func=cmd_gateway)

    http = sub.add_parser("http", help="Serve a Streamable HTTP MCP gateway")
    http.add_argument("--policy", required=True, help="Path to policy file (.json or .yaml)")
    http.add_argument("--host", default="127.0.0.1")
    http.add_argument("--port", type=int, default=8000)
    http.add_argument("--bearer-token", help="Development bearer token; use an external OIDC adapter in production")
    http.add_argument("--subject", default="local-user")
    http.add_argument("--tenant", default="default")
    http.add_argument("--role", action="append", default=[])
    http.add_argument("--receipts", help="Append decision receipts to this file")
    http.add_argument("upstream", nargs=argparse.REMAINDER,
                      help="Upstream command, preceded by --")
    http.set_defaults(func=cmd_http)

    v = sub.add_parser("validate", help="Validate and summarize a policy")
    v.add_argument("--policy", required=True, help="Path to policy file (.json or .yaml)")
    v.set_defaults(func=cmd_validate)

    d = sub.add_parser("demo", help="Run the deterministic three-request safe demonstration")
    d.add_argument("--policy", default="policies/examples/default-deny.json")
    d.add_argument("--receipts", help="Write demo receipts as JSONL")
    d.set_defaults(func=cmd_demo)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
