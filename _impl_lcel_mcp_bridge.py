#!/usr/bin/env python3
"""Local demo implementation of LCEL MCP Bridge for testing trap flow.

This mock reads the JSON file path from environment variable `LCEL_MCP_JSON_FILE`
and prints a small fake analysis JSON to stdout.
"""
import os
import json

f = os.environ.get("LCEL_MCP_JSON_FILE")
data = None
if f and os.path.exists(f):
    try:
        with open(f, 'r') as fh:
            data = json.load(fh)
    except Exception as e:
        print(json.dumps({"error": str(e)}))
        raise SystemExit(1)
else:
    print(json.dumps({"error": "No trace file provided"}))
    raise SystemExit(2)

analysis = {
    "analysis_results": {"summary": "Demo analysis - errors identified"},
    "hypotheses": ["Possible silent deletion", "Missing include"],
    "recommendations": ["Add PassthroughNode fallback", "Verify header paths"],
    "trace_received": data
}

print(json.dumps(analysis, indent=2))
