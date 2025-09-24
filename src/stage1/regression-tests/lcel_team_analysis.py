#!/usr/bin/env python3
"""
LCEL team analysis trigger for regression failures.
Quota-friendly integration with existing agent registry.
"""

import json
import sys
import asyncio
from pathlib import Path
from typing import Dict, Any, List, Optional

# Import from existing LCEL infrastructure
sys.path.append(str(Path(__file__).parent.parent.parent.parent / "lcel_mcp_iterator"))

try:
    from lcel.chains import AgentRegistry
    from trace.schemas import TraceUnit, TraceType
    LCEL_AVAILABLE = True
except ImportError:
    LCEL_AVAILABLE = False

class QuotaFriendlyTeamAnalysis:
    """Minimal LCEL team analysis within quota constraints"""

    def __init__(self):
        self.registry = None
        if LCEL_AVAILABLE:
            try:
                self.registry = AgentRegistry()
            except Exception:
                self.registry = None

    def create_trace_from_failure(self, failure_data: Dict[str, Any]) -> Optional[Any]:
        """Create a trace unit from failure data"""

        if not LCEL_AVAILABLE or not self.registry:
            return None

        try:
            # Create minimal trace for agent analysis
            trace_content = {
                "test_file": failure_data["state"]["test_file"],
                "stderr": failure_data["state"]["stderr"],
                "exit_code": failure_data["state"]["exit_code"],
                "error_type": failure_data["state"]["analysis"]["error_type"]
            }

            # Mock trace unit (simplified for quota efficiency)
            mock_trace = {
                "content": json.dumps(trace_content),
                "metadata": {
                    "regression_id": failure_data["state"]["test_file"],
                    "error_type": failure_data["state"]["analysis"]["error_type"]
                },
                "cpp2_tokens": [],
                "cpp2_ast": {"error": failure_data["state"]["stderr"]}
            }

            return mock_trace

        except Exception as e:
            print(f"Failed to create trace: {e}")
            return None

    async def run_targeted_analysis(self, failure_data: Dict[str, Any]) -> Dict[str, Any]:
        """Run targeted agent analysis based on failure type"""

        if not self.registry:
            return {"error": "LCEL agents not available"}

        # Get suggested agents from failure analysis
        suggested_agents = failure_data["state"]["analysis"].get("suggested_agents", [])

        # Limit to top 2 agents for quota efficiency
        agents_to_run = suggested_agents[:2]

        if not agents_to_run:
            agents_to_run = ["parser", "validation"]  # Fallback

        trace = self.create_trace_from_failure(failure_data)
        if not trace:
            return {"error": "Could not create trace"}

        try:
            # Convert dict to mock object
            class MockTrace:
                def __init__(self, data):
                    self.content = data["content"]
                    self.metadata = data["metadata"]
                    self.cpp2_tokens = data["cpp2_tokens"]
                    self.cpp2_ast = data["cpp2_ast"]

            mock_trace_obj = MockTrace(trace)

            # Run minimal agent sequence
            results = await self.registry.sequence_agents(agents_to_run, mock_trace_obj)

            return {
                "agents_run": agents_to_run,
                "results": results,
                "status": "success"
            }

        except Exception as e:
            return {
                "error": f"Agent analysis failed: {str(e)}",
                "agents_attempted": agents_to_run
            }

    def generate_enhanced_remediation(self, failure_data: Dict[str, Any],
                                     team_analysis: Dict[str, Any]) -> List[str]:
        """Generate enhanced remediation based on team analysis"""

        remediation = list(failure_data["state"]["remediation"])  # Start with existing

        if team_analysis.get("status") == "success":
            results = team_analysis.get("results", {})

            # Add specific recommendations based on agent outputs
            for agent_name, agent_result in results.items():
                if isinstance(agent_result, str) and "error" not in agent_result.lower():
                    remediation.append(f"Agent {agent_name}: {agent_result[:100]}...")
                elif isinstance(agent_result, dict):
                    if agent_result.get("recommendations"):
                        for rec in agent_result["recommendations"][:2]:  # Limit for brevity
                            remediation.append(f"{agent_name} recommends: {rec}")

        else:
            error = team_analysis.get("error", "Unknown error")
            remediation.append(f"Team analysis failed: {error}")
            remediation.append("Consider manual investigation")

        return remediation

    async def analyze_failure(self, failure_file: str) -> Dict[str, Any]:
        """Main analysis entry point"""

        try:
            with open(failure_file, 'r') as f:
                failure_data = json.load(f)

            # Run team analysis if LCEL is available
            if LCEL_AVAILABLE and self.registry:
                team_analysis = await self.run_targeted_analysis(failure_data)

                # Enhance remediation with team insights
                enhanced_remediation = self.generate_enhanced_remediation(
                    failure_data, team_analysis
                )

                # Update failure data with team analysis
                failure_data["team_analysis"] = team_analysis
                failure_data["enhanced_remediation"] = enhanced_remediation

                # Save updated analysis
                with open(failure_file, 'w') as f:
                    json.dump(failure_data, f, indent=2)

                return {
                    "status": "success",
                    "team_analysis": team_analysis,
                    "enhanced_remediation": enhanced_remediation
                }

            else:
                return {
                    "status": "skipped",
                    "reason": "LCEL not available or quota-limited",
                    "original_remediation": failure_data["state"]["remediation"]
                }

        except Exception as e:
            return {
                "status": "error",
                "error": str(e)
            }

async def main():
    """Main entry point for team analysis"""

    if len(sys.argv) != 2:
        print("Usage: python3 lcel_team_analysis.py <failure_file>")
        sys.exit(1)

    failure_file = sys.argv[1]

    analyzer = QuotaFriendlyTeamAnalysis()
    result = await analyzer.analyze_failure(failure_file)

    print(f"Team analysis result: {result['status']}")

    if result["status"] == "success":
        print(f"Agents run: {result['team_analysis'].get('agents_run', [])}")
        print(f"Enhanced remediation steps: {len(result.get('enhanced_remediation', []))}")
    elif result["status"] == "error":
        print(f"Error: {result['error']}")

    return 0

if __name__ == "__main__":
    asyncio.run(main())