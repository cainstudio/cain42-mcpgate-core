# Integrations

## MCP-style stdio proxy

The implemented integration is a newline-delimited JSON-RPC filter. It evaluates `tools/call`, forwards allowed requests unchanged, and returns an error for denied or approval-required requests:

```bash
cat examples/messages.jsonl | mcpgate proxy \
  --policy policies/examples/default-deny.json \
  --receipts decisions.jsonl
```

This is a transport adapter, not a complete MCP server or an assertion that every agent action is intercepted.

## Claude Desktop and Cursor

The repository includes copyable stdio configuration examples in `examples/claude-desktop-mcp.json` and `examples/cursor-mcp.json`. Replace the policy path with an absolute path. These examples protect tool calls that traverse the configured stdio proxy.

## LangGraph, LangChain, and OpenAI tool calling

No native adapter is implemented in this release candidate. Integrating those frameworks requires routing their tool-call boundary through the same evaluator; it must not be advertised as complete until an executable adapter and tests exist.
