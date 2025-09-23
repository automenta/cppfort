trap_ninja - tiny Ninja wrapper to trap C++ build failures
========================================================

This small example shows how to wrap a C++ compile with a script that:

- tees stdout/stderr so the user sees compiler output live
- captures the last N lines of stderr (stacktraces / error context)
- writes a small JSON trace file and sets `LCEL_MCP_JSON_FILE` so the root
  `lcel_mcp_bridge.py` shim can pick it up and send it to the LCEL analysis

Usage:

```bash
cd tools/trap_ninja
ninja -v # builds 'hello' by default
ninja -v fail # runs the trap wrapper; will fail and invoke LCEL bridge
```

The wrapper script `trap_cpp_build.sh` will create a trace JSON and invoke the
LCEL bridge shim. Adjust paths to `lcel_mcp_bridge.py` in the script if your
repo layout differs.
