LCEL MCP Bridge
================

This package provides a CLI `lcel-mcp-bridge` that runs the LCEL MCP bridge. When installed, the entrypoint will delegate to the repository script `lcel_mcp_bridge.py` if present, or expect a module implementation.

Install with:

```bash
pip install .
```

Run:

```bash
lcel-mcp-bridge '{"trace": {...}}'
```
