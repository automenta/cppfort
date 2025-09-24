#!/usr/bin/env python3
"""Local demo implementation of LCEL MCP Bridge for testing trap flow.

This mock reads the JSON either from argv[1] (raw JSON or a path) or from the
environment variable `LCEL_MCP_JSON_FILE` and prints a small fake analysis JSON to stdout.
"""
import os
import sys
import json
from pathlib import Path


def _load_input():
    # 1) If argv[1] provided, try parse as JSON. If that fails, treat as path.
    if len(sys.argv) > 1:
        candidate = sys.argv[1]
        try:
            return json.loads(candidate)
        except Exception:
            p = Path(candidate)
            if p.exists():
                return json.loads(p.read_text(encoding='utf-8'))
            raise

    # 2) Otherwise check LCEL_MCP_JSON_FILE env var
    envp = os.environ.get("LCEL_MCP_JSON_FILE")
    if envp:
        p = Path(envp)
        if p.exists():
            return json.loads(p.read_text(encoding='utf-8'))

    raise FileNotFoundError("No trace JSON provided via argv or LCEL_MCP_JSON_FILE")


def main():
    try:
        data = _load_input()
    except FileNotFoundError as e:
        print(json.dumps({"error": str(e)}), flush=True)
        raise SystemExit(2)
    except Exception as e:
        print(json.dumps({"error": f"Failed to read trace JSON: {e}"}), flush=True)
        raise SystemExit(1)

    analysis = {
        "analysis_results": {"summary": "Demo analysis - errors identified"},
        "hypotheses": ["Possible silent deletion", "Missing include"],
        "recommendations": ["Add PassthroughNode fallback", "Verify header paths"],
        "trace_received": data,
    }

    print(json.dumps(analysis, indent=2), flush=True)


if __name__ == '__main__':
    main()
