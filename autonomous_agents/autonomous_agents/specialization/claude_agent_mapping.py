"""Maps Claude's primary→sub-agent flow to our autonomous agent components.

Copyright (C) 2025 CppFort Trustless Compiler Project

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU Affero General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU Affero General Public License for more details.

You should have received a copy of the GNU Affero General Public License
along with this program.  If not, see <https://www.gnu.org/licenses/>.
"""

from typing import Dict, List, Any, Optional
from .transcript_manager import TranscriptManager


class ClaudeAgentMapping:
    """Maps our components to Claude's proven agent architecture patterns."""

    def __init__(self, transcript_manager: TranscriptManager):
        self.transcript = transcript_manager

        # Register our specialized agents using Claude's pattern
        self._register_specialized_agents()

    def _register_specialized_agents(self):
        """Register our agents with Claude-style descriptions and system prompts."""

        # Pattern Analyzer Agent (mirrors Claude's AST analysis capabilities)
        self.transcript.register_agent(
            agent_type="pattern_analyzer",
            description="Analyze Python test files using AST without execution. Identify specialization patterns, imports, functions, complexity. Use when asked to analyze test patterns, discover agent specializations, or examine code structure.",
            system_prompt="""You are a specialized Pattern Analysis Agent.

Your role: Analyze test files using AST parsing to discover agent specialization patterns.

Tools available: AST parser, file reader, pattern recognition algorithms

Key capabilities:
- Parse Python files without execution
- Identify 8 specialization types: consensus, communication, resource, error_handling, monitoring, coordination, adaptation, discovery
- Calculate complexity scores
- Extract imports, functions, classes
- Discover clusters of similar test patterns

Important: Respond to primary agent with structured analysis results. Format findings as JSON with pattern_type, complexity_score, and specialization_suggestions.""",
            tools=["ast_parser", "file_reader", "pattern_matcher"]
        )

        # Specialization Detector Agent (mirrors Claude's learning/tracking)
        self.transcript.register_agent(
            agent_type="specialization_detector",
            description="Track agent specialization evolution over multiple iterations. Store learning in .target/ state. Measure performance improvements from specialization. Use when tracking agent development, measuring improvements, or persisting specialization data.",
            system_prompt="""You are a specialized Agent Evolution Tracking Agent.

Your role: Track how agents specialize over time and measure performance gains.

Tools available: State persistence, performance metrics, evolution tracking

Key capabilities:
- Store specialization data in .target/share/autonomous_agents/data/
- Track agent affinity for different test types
- Measure 15-25% performance improvements from specialization
- Persist learning across sessions without touching source tree

Important: Respond to primary agent with evolution metrics and improvement measurements. Store all state in .target/ hierarchy - never pollute source tree.""",
            tools=["state_manager", "metrics_tracker", "evolution_analyzer"]
        )

        # Test Runner Agent (mirrors Claude's orchestration capabilities)
        self.transcript.register_agent(
            agent_type="test_runner",
            description="Orchestrate test execution with agent specialization. Coordinate pattern_analyzer and specialization_detector. Generate reports in .target/reports/. Use when running specialization analysis, coordinating multiple agents, or generating final reports.",
            system_prompt="""You are a specialized Test Orchestration Agent.

Your role: Coordinate multiple agents to run specialization analysis on 40 regression tests.

Tools available: Agent orchestrator, test executor, report generator

Key capabilities:
- Delegate tasks to pattern_analyzer and specialization_detector agents
- Execute test analysis on src/stage1/regression-tests/
- Generate JSON reports in .target/reports/specialization_report.json
- Coordinate agent consensus and conflict resolution
- Follow .target/{bin,lib,share,etc,doc} hierarchy for outputs

Important: Respond to primary agent with orchestration results and report locations. Ensure clean source tree - all outputs to .target/.""",
            tools=["agent_orchestrator", "test_executor", "report_generator"]
        )

    def primary_agent_delegate(self, task_description: str,
                             context_data: Dict[str, Any]) -> Dict[str, Any]:
        """Primary agent delegates task to appropriate sub-agent (Claude's pattern)."""

        # Route task to appropriate agent based on description
        agent_type = self.transcript.route_task_to_agent(task_description)

        if not agent_type:
            return {"error": "No suitable agent found for task", "task": task_description}

        # Generate unique context ID for this delegation
        import uuid
        context_id = f"{agent_type}_{uuid.uuid4().hex[:8]}"

        # Delegate to sub-agent (Claude's primary→sub-agent flow)
        delegation_result = self.transcript.delegate_to_agent(
            agent_type=agent_type,
            task_prompt=task_description,
            context_id=context_id,
            parent_context="primary_agent"
        )

        # Add context data for the sub-agent
        delegation_result.update(context_data)

        return delegation_result

    def coordinate_specialization_analysis(self, regression_tests_dir: str) -> Dict[str, Any]:
        """Coordinate all agents for specialization analysis (our main workflow)."""

        session_id = f"specialization_analysis_{int(time.time())}"
        results = {}

        # Step 1: Delegate pattern analysis (primary → pattern_analyzer)
        pattern_task = f"Analyze test patterns in directory {regression_tests_dir} to discover agent specialization opportunities"

        pattern_delegation = self.primary_agent_delegate(pattern_task, {
            "regression_tests_dir": regression_tests_dir,
            "analysis_type": "specialization_discovery"
        })

        results["pattern_analysis"] = pattern_delegation

        # Step 2: Delegate evolution tracking (primary → specialization_detector)
        evolution_task = f"Track specialization evolution and measure performance improvements from pattern analysis results"

        evolution_delegation = self.primary_agent_delegate(evolution_task, {
            "pattern_results": pattern_delegation,
            "state_persistence": True
        })

        results["evolution_tracking"] = evolution_delegation

        # Step 3: Delegate test orchestration (primary → test_runner)
        orchestration_task = f"Orchestrate specialization analysis with pattern_analyzer and specialization_detector, generate final report"

        orchestration_delegation = self.primary_agent_delegate(orchestration_task, {
            "pattern_results": pattern_delegation,
            "evolution_results": evolution_delegation,
            "output_dir": ".target/reports/",
            "report_format": "specialization_report.json"
        })

        results["orchestration"] = orchestration_delegation

        # Persist transcript for debugging/analysis
        transcript_file = self.transcript.persist_transcript(session_id)
        results["transcript_file"] = transcript_file

        return results

    def simulate_claude_response_flow(self, agent_type: str, context_id: str,
                                    mock_response: Dict[str, Any]) -> None:
        """Simulate how Claude sub-agents respond to primary agent."""

        # Sub-agent processes task and responds (in Claude, this is internal)
        # Here we simulate the response for testing

        response_content = {
            "agent_type": agent_type,
            "status": "completed",
            "results": mock_response,
            "message_to_primary": f"Task completed by {agent_type} agent. Results available in context {context_id}.",
            "next_actions": mock_response.get("next_actions", [])
        }

        # Record response (sub-agent → primary agent)
        self.transcript.agent_response(context_id, response_content)

    def get_coordination_status(self) -> Dict[str, Any]:
        """Get status of current agent coordination (monitoring)."""
        return {
            "transcript_summary": self.transcript.get_transcript_summary(),
            "registered_agents": list(self.transcript.agent_registry.keys()),
            "active_contexts": len(self.transcript.active_contexts),
            "claude_mapping_active": True
        }


# Import time for session IDs
import time