#!/usr/bin/env python3
"""
MCP LCEL Analysis Tool Iterator - Called from MCP server for trace analysis.

Input: JSON trace on stdin
Output: JSON analysis/hypotheses on stdout
"""

import sys
import json
from pathlib import Path
import asyncio

# Ensure repository root is on sys.path so package-absolute imports resolve when
# running this script directly (not installed as a package).
REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lcel_mcp_iterator.lcel.chains import AgentRegistry, cpp2_debug_chain
from lcel_mcp_iterator.trace.schemas import TraceUnit
from tools.provider_manager import ProviderManager  # Quota rotation

class MCPRegressionIterator:
    def __init__(self, workspace_root: str = "/Users/jim/work/cppfort"):
        self.workspace_root = Path(workspace_root)
        self.registry = AgentRegistry()
        self.quota_manager = ProviderManager()  # For agent LLM rotation

    async def analyze_trace(self, trace_data: dict) -> dict:
        """Analyze trace using LCEL agents (MCP tool mode)."""
        trace = TraceUnit(**trace_data)  # Deserialize

        # Run comprehensive sequence with quota
        sequence = self.registry.get_optimal_sequence("comprehensive")
        analysis_results = await cpp2_debug_chain(trace, sequence)

        # Generate hypotheses (quota-rotated)
        reg_id = trace.metadata.get('regression_id', 'unknown')
        reg_agent = self.registry.get_agent('regression')
        provider = self.quota_manager.select_provider()
        if provider:
            self.quota_manager.record_usage(provider)
        hypotheses = await reg_agent.generate_hypotheses(reg_id, trace)

        recommendations = []  # Extract from analysis_results
        for agent_name, output in analysis_results.items():
            if isinstance(output, dict) and "recommendations" in output:
                recommendations.extend(output["recommendations"])

        return {
            "analysis_results": analysis_results,
            "hypotheses": [h.model_dump() for h in hypotheses],
            "recommendations": recommendations
        }

def main():
    try:
        input_json = sys.stdin.read().strip()
        if not input_json:
            print(json.dumps({"error": "No trace JSON on stdin"}), flush=True)
            sys.exit(1)

        trace_data = json.loads(input_json)
        iterator = MCPRegressionIterator()
        output = asyncio.run(iterator.analyze_trace(trace_data))

        print(json.dumps(output, indent=2), flush=True)
    except Exception as e:
        print(json.dumps({"error": str(e)}), flush=True)
        sys.exit(1)

if __name__ == '__main__':
    main()