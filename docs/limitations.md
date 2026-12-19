# Limitations

- MCPGate evaluates only requests routed through its local proxy or CLI.
- It is not a complete MCP transport or server implementation.
- It cannot secure a compromised host, runtime, or tool implementation.
- An allowed operation may still disclose data or cause side effects.
- Receipts are local JSONL evidence and are not immutable or externally attested.
- Native LangGraph, LangChain, and OpenAI adapters are not included.
- Claude Desktop and Cursor examples describe stdio proxy configuration boundaries.
