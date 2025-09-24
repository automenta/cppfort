"""LCEL MCP Bridge implementation - packaged version"""
from __future__ import annotations

import sys
import json
from pathlib import Path
import asyncio
import warnings

# Add lcel_mcp_iterator to path - assume it's installed alongside or in repo
_repo_root = Path(__file__).resolve().parents[2]
_lcel_path = _repo_root / 'lcel_mcp_iterator'
if _lcel_path.exists():
    sys.path.insert(0, str(_lcel_path))

# Global variable to store import error
_import_error = None

try:
    from lcel.chains import AgentRegistry, cpp2_debug_chain
    from trace.schemas import TraceUnit
    from agents.regression_agent import RegressionAgent
    from tools.provider_manager import ProviderManager  # For quota
except ImportError as e:
    _import_error = str(e)

def main():
    # Quiet noisy urllib3 warning when Python is built with LibreSSL (CI/macOS)
    try:
        from urllib3.exceptions import NotOpenSSLWarning
        warnings.filterwarnings("ignore", category=NotOpenSSLWarning)
    except Exception:
        pass

    """Main implementation - same as original lcel_mcp_bridge.py"""
    if _import_error:
        print(json.dumps({'error': f'LCEL modules not available: {_import_error}'}), flush=True)
        return 1

    if len(sys.argv) < 2:
        print(json.dumps({'error': 'No trace JSON provided'}), flush=True)
        return 1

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
            return 0
    except Exception as e:
        print(json.dumps({'error': str(e)}), flush=True)
        return 1