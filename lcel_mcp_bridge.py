"""Shim for LCEL MCP Bridge kept at repository root for backward compatibility.

This file delegates to the installed package `lcel_mcp_bridge` if available, otherwise
executes the local script implementation if present in the same folder hierarchy.
"""
from __future__ import annotations

import os
import sys
import json
from pathlib import Path


def _read_json_from_env_file():
    p = os.environ.get("LCEL_MCP_JSON_FILE")
    if not p:
        return None
    try:
        return Path(p).read_text()
    except Exception:
        return None


def main():
    # If operator provided a JSON via env file, synthesize argv so downstream code gets it as argv[1]
    json_from_file = _read_json_from_env_file()
    if json_from_file is not None:
        # Inject as first arg and clear env var for child imports
        sys.argv = [sys.argv[0], json_from_file]

    args = sys.argv[1:]
    try:
        # Try to import installed package entrypoint
        import lcel_mcp_bridge.cli as cli_mod  # type: ignore
        return cli_mod.cli()
    except Exception:
        # Fallback: attempt to run local implementation script if present
        local = Path(__file__).parent / "_impl_lcel_mcp_bridge.py"
        if local.exists():
            from subprocess import run
            return run([sys.executable, str(local)] + args).returncode

    print(json.dumps({"error": "LCEL MCP Bridge not found (install package or provide implementation)."}))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
#!/usr/bin/env python3
"""LCEL MCP Bridge: Invokes LCEL agents for MCP server analysis requests.

Usage from C++ MCP: subprocess.call(['python3', 'lcel_mcp_bridge.py', trace_json_str])
Returns JSON on stdout: {'analysis_results': dict, 'hypotheses': list, 'recommendations': list}
"""

import sys
import json
from pathlib import Path
import asyncio

# Add lcel_mcp_iterator to path
sys.path.insert(0, str(Path(__file__).parent / 'lcel_mcp_iterator'))

from lcel.chains import AgentRegistry, cpp2_debug_chain
from trace.schemas import TraceUnit
from agents.regression_agent import RegressionAgent
from tools.provider_manager import ProviderManager  # For quota

def main():
    if len(sys.argv) < 2:
        print(json.dumps({'error': 'No trace JSON provided'}), flush=True)
        sys.exit(1)

    try:
        trace_json = sys.argv[1]
        trace_data = json.loads(trace_json)
        trace = TraceUnit(**trace_data)  # Deserialize trace

        # Quota-aware registry
        registry = AgentRegistry()
        quota_manager = ProviderManager()
        # Inject quota to agents if needed (e.g., for LLM selection)

        # Run comprehensive sequence
        sequence = registry.get_optimal_sequence("comprehensive")
        analysis_results = asyncio.run(cpp2_debug_chain(trace, sequence))

        # Generate hypotheses with quota
        reg_agent = registry.get_agent('regression')
        provider = quota_manager.select_provider()
        if provider:
            quota_manager.record_usage(provider)
        hypotheses = asyncio.run(reg_agent.generate_hypotheses(trace.metadata['regression_id'], trace, trace.metadata))

        recommendations = []  # Extract from analysis_results as before

        output = {
            'analysis_results': analysis_results,
            'hypotheses': [h.model_dump() for h in hypotheses],
            'recommendations': recommendations
        }
        print(json.dumps(output, indent=2), flush=True)
    except Exception as e:
        print(json.dumps({'error': str(e)}), flush=True)
        sys.exit(1)

if __name__ == '__main__':
    main()
