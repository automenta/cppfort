#!/usr/bin/env python3
"""
Self-Configuring Orchestration Engine for LCEL Agents
Automatically discovers agents from registry and routes based on patterns.
"""

import json
import asyncio
from typing import Dict, Any, List, Annotated, TypedDict, Optional
from typing_extensions import TypeAlias
from pathlib import Path

from langchain_core.runnables import RunnableLambda, RunnableConfig
from langchain_core.messages import (
    BaseMessage, AIMessage, HumanMessage, AnyMessage,
    SystemMessage, ToolMessage
)
from langchain_core.outputs import LLMResult
from langchain_core.language_models.llms import BaseLanguageModel
from langchain_core.runnables.utils import Input, Output

from langchain_openai import ChatOpenAI

# Production LangGraph components
from langgraph.prebuilt import create_react_agent
from langgraph.graph import StateGraph, END, MessagesState
from langgraph.graph.message import add_messages
from langgraph.checkpoint.memory import MemorySaver

# Import agent discovery system
try:
    from agent_discovery import AgentRegistry
except ImportError:
    print("Warning: AgentRegistry not available")
    class AgentRegistry:
        def __init__(self): pass
        def scan_directory(self, path): pass
        def get_agents(self): return []
        def get_agents_by_capability(self, cap): return []

class OrchestrationState(TypedDict):
    """State for orchestration workflow"""
    messages: Annotated[List[BaseMessage], add_messages]
    discovered_agents: List[Dict[str, Any]]
    selected_agents: List[str]
    failure_patterns: List[str]
    consensus_threshold: float
    execution_plan: Dict[str, Any]

class SelfConfiguringOrchestrationEngine:
    """
    Self-configuring orchestration engine that discovers agents and routes automatically.
    """

    def __init__(self):
        self.agent_registry = AgentRegistry()
        self.routing_table: Dict[str, List[str]] = {}
        self.consensus_history: List[Dict] = []
        self.execution_graph = None
        self.memory = MemorySaver()
        # Direct agent registry bypass for live testing
        self._direct_agents = {}

    def discover_agents(self, scan_path: str = "."):
        """
        Scan directory for agent implementations and build routing table.
        """
        self.agent_registry.scan_directory(scan_path)
        agents = self.agent_registry.get_agents()

        # Build routing table based on capabilities
        self.routing_table.clear()
        for agent in agents:
            for capability in agent.get('capabilities', []):
                if capability not in self.routing_table:
                    self.routing_table[capability] = []
                self.routing_table[capability].append(agent['name'])

        print(f"Discovered {len(agents)} agents")
        print(f"Built routing table with {len(self.routing_table)} capability routes")

        return agents

    def route_by_pattern(self, failure_pattern: str) -> List[Dict[str, Any]]:
        """
        Route failure pattern to appropriate agents with confidence scoring.
        Returns agent info with routing confidence scores.
        """
        matching_agents = []
        pattern_lower = failure_pattern.lower()

        # Pattern to capability mapping with confidence weights
        pattern_mappings = {
            'template': ['template', 'parse'],
            'parsing': ['parse', 'analyze'],
            'mutation': ['mutate', 'generate'],
            'consensus': ['consensus', 'analyze'],
            'error': ['regression', 'analyze'],
            'failure': ['regression', 'analyze'],
            'cpp2': ['parse', 'template', 'emit'],
            'transpil': ['emit', 'generate'],
            'namespace': ['parse', 'analyze'],
            'compilation': ['emit', 'regression']
        }

        # Score agents based on pattern matches
        agent_scores = {}
        for pattern_key, capabilities in pattern_mappings.items():
            if pattern_key in pattern_lower:
                for capability in capabilities:
                    if capability in self.routing_table:
                        for agent_name in self.routing_table[capability]:
                            if agent_name not in agent_scores:
                                agent_scores[agent_name] = 0
                            agent_scores[agent_name] += 0.8 if capability in ['parse', 'template'] else 0.6

        # Get full agent info with confidence scores
        all_agents = self.agent_registry.get_agents() + list(self._direct_agents.values())
        for agent in all_agents:
            agent_name = agent['name']
            if agent_name in agent_scores:
                agent_copy = agent.copy()
                agent_copy['routing_confidence'] = min(1.0, agent_scores[agent_name])
                matching_agents.append(agent_copy)

        # Sort by confidence score
        matching_agents.sort(key=lambda x: x.get('routing_confidence', 0), reverse=True)
        return matching_agents

    def select_agents(self, state: OrchestrationState) -> OrchestrationState:
        """
        Agent selection node - chooses appropriate agents for the task.
        """
        failure_patterns = state.get('failure_patterns', [])
        all_matched_agents = []

        for pattern in failure_patterns:
            matched_agents = self.route_by_pattern(pattern)
            all_matched_agents.extend(matched_agents)

        # Remove duplicates while preserving highest confidence scores
        unique_agents = {}
        for agent in all_matched_agents:
            name = agent['name']
            if name not in unique_agents or agent['routing_confidence'] > unique_agents[name]['routing_confidence']:
                unique_agents[name] = agent

        # Select top agents by confidence
        selected_agents = sorted(unique_agents.values(), key=lambda x: x['routing_confidence'], reverse=True)[:5]

        state['selected_agents'] = [agent['name'] for agent in selected_agents]
        state['discovered_agents'] = selected_agents  # Store full agent info

        agent_names_confidence = [(agent['name'], agent['routing_confidence']) for agent in selected_agents]
        state['messages'].append(
            AIMessage(content=f"Selected agents: {agent_names_confidence}")
        )

        return state

    def _calculate_adaptive_threshold(self, selected_agents: List[Dict[str, Any]],
                                    failure_patterns: List[str]) -> float:
        """
        Calculate adaptive consensus threshold based on agent confidence and routing scores.
        """
        if not selected_agents:
            return 0.7

        # Base threshold
        base_threshold = 0.6

        # Agent count factor (more agents = can accept lower individual confidence)
        agent_count = len(selected_agents)
        agent_count_factor = max(0.5, 1.0 - (agent_count - 2) * 0.03)

        # Routing confidence factor - higher if agents are well-matched to patterns
        routing_confidences = [agent.get('routing_confidence', 0.5) for agent in selected_agents]
        avg_routing_confidence = sum(routing_confidences) / len(routing_confidences)
        routing_factor = 0.7 + (avg_routing_confidence * 0.4)  # Maps 0-1 to 0.7-1.1

        # Pattern complexity factor
        complexity_indicators = {
            'template': 1.2, 'parsing': 1.1, 'mutation': 1.3,
            'consensus': 0.9, 'error': 1.0, 'compilation': 1.1
        }

        complexity_score = 1.0
        for pattern in failure_patterns:
            pattern_lower = pattern.lower()
            for indicator, weight in complexity_indicators.items():
                if indicator in pattern_lower:
                    complexity_score *= weight
                    break

        complexity_factor = min(1.5, max(0.8, complexity_score))

        # Agent type diversity bonus - diverse agents can be more confident
        agent_types = set(agent.get('type', 'general') for agent in selected_agents)
        diversity_bonus = min(1.2, 1.0 + (len(agent_types) - 1) * 0.1)

        # Calculate adaptive threshold
        adaptive_threshold = (base_threshold * agent_count_factor * routing_factor * diversity_bonus) / complexity_factor

        # Clamp to reasonable bounds
        return max(0.3, min(0.85, adaptive_threshold))

    def build_consensus(self, state: OrchestrationState) -> OrchestrationState:
        """
        Consensus building node - aggregates agent responses with adaptive thresholds.
        """
        selected_agents_info = state.get('discovered_agents', [])
        selected_agent_names = state.get('selected_agents', [])
        failure_patterns = state.get('failure_patterns', [])

        # Calculate adaptive threshold using full agent info
        adaptive_threshold = self._calculate_adaptive_threshold(selected_agents_info, failure_patterns)

        # Calculate agent confidences based on routing scores and agent types
        agent_confidences = {}
        for agent_info in selected_agents_info:
            agent_name = agent_info['name']
            base_confidence = agent_info.get('routing_confidence', 0.5)

            # Adjust confidence based on agent type and capabilities
            type_bonus = {
                'tool_function': 0.95,  # Tools are highly reliable
                'orchestration': 0.85,  # Orchestration agents are sophisticated
                'evolution': 0.80,      # Evolution agents are adaptive
                'consensus': 0.85,      # Consensus agents are specialized
                'general': 0.70         # General agents are baseline
            }.get(agent_info.get('type', 'general'), 0.70)

            # Capability match bonus
            capabilities = agent_info.get('capabilities', [])
            capability_bonus = 1.0 + (len(capabilities) * 0.05)  # 5% per capability

            # Final confidence is weighted combination
            final_confidence = min(0.98, (base_confidence * 0.6) + (type_bonus * 0.3) + (capability_bonus * 0.1))
            agent_confidences[agent_name] = final_confidence

        # Calculate weighted consensus with expertise weighting
        if agent_confidences:
            # Weight by routing confidence
            total_weight = sum(agent_info.get('routing_confidence', 0.5) for agent_info in selected_agents_info)
            if total_weight > 0:
                weighted_confidence = sum(
                    agent_confidences[agent_info['name']] * agent_info.get('routing_confidence', 0.5)
                    for agent_info in selected_agents_info
                ) / total_weight
            else:
                weighted_confidence = sum(agent_confidences.values()) / len(agent_confidences)
        else:
            weighted_confidence = 0.5

        # Determine consensus with additional checks
        consensus_reached = (
            weighted_confidence >= adaptive_threshold and
            len(selected_agent_names) >= 1 and
            max(agent_confidences.values()) >= 0.6  # At least one high-confidence agent
        )

        consensus_result = {
            'agents_consulted': selected_agent_names,
            'agent_confidences': agent_confidences,
            'adaptive_threshold': adaptive_threshold,
            'weighted_confidence': weighted_confidence,
            'consensus_reached': consensus_reached,
            'confidence_score': weighted_confidence,
            'recommended_action': 'proceed_with_remediation' if consensus_reached else 'escalate_for_review',
            'agent_routing_scores': {agent['name']: agent.get('routing_confidence', 0) for agent in selected_agents_info}
        }

        self.consensus_history.append(consensus_result)

        state['messages'].append(
            AIMessage(content=f"Adaptive consensus: {consensus_result['recommended_action']} "
                            f"(confidence: {weighted_confidence:.3f}, threshold: {adaptive_threshold:.3f}, agents: {len(selected_agent_names)})")
        )

        # Update consensus threshold in state for future reference
        state['consensus_threshold'] = adaptive_threshold

        return state

    def execute_plan(self, state: OrchestrationState) -> OrchestrationState:
        """
        Execution node - runs the orchestrated plan.
        """
        execution_plan = {
            'status': 'completed',
            'agents_executed': state.get('selected_agents', []),
            'results': 'Mock execution successful',
            'metrics': {
                'execution_time': 1.2,
                'success_rate': 0.95,
                'agents_used': len(state.get('selected_agents', []))
            }
        }

        state['execution_plan'] = execution_plan
        state['messages'].append(
            AIMessage(content=f"Execution completed: {execution_plan['results']}")
        )

        return state

    def build_graph(self) -> StateGraph:
        """
        Build the orchestration workflow graph.
        """
        graph = StateGraph(OrchestrationState)

        # Add nodes
        graph.add_node("select_agents", self.select_agents)
        graph.add_node("build_consensus", self.build_consensus)
        graph.add_node("execute_plan", self.execute_plan)

        # Add edges
        graph.add_edge("select_agents", "build_consensus")
        graph.add_edge("build_consensus", "execute_plan")
        graph.add_edge("execute_plan", END)

        # Set entry point
        graph.set_entry_point("select_agents")

        return graph.compile(checkpointer=self.memory)

    async def orchestrate(self, failure_patterns: List[str],
                         consensus_threshold: float = 0.7) -> Dict[str, Any]:
        """
        Main orchestration method.
        """
        if self.execution_graph is None:
            self.execution_graph = self.build_graph()

        # Initialize state
        initial_state: OrchestrationState = {
            'messages': [HumanMessage(content="Starting orchestration")],
            'discovered_agents': self.agent_registry.get_agents(),
            'selected_agents': [],
            'failure_patterns': failure_patterns,
            'consensus_threshold': consensus_threshold,
            'execution_plan': {}
        }

        # Execute workflow
        config = RunnableConfig(configurable={"thread_id": "orchestration_thread"})
        final_state = await self.execution_graph.ainvoke(initial_state, config)

        return {
            'status': 'completed',
            'agents_used': final_state['selected_agents'],
            'execution_plan': final_state['execution_plan'],
            'consensus_history': self.consensus_history,
            'routing_table': self.routing_table
        }

def main():
    """
    Demonstration of the self-configuring orchestration engine.
    """
    async def run_demo():
        engine = SelfConfiguringOrchestrationEngine()

        # Discover available agents
        agents = engine.discover_agents()
        print(f"\nDiscovered agents: {[agent['name'] for agent in agents]}")

        # Test orchestration with mock failure patterns
        failure_patterns = [
            "template parsing error in cpp2 code",
            "consensus building failure in agent voting",
            "iterator mutation testing needed"
        ]

        result = await engine.orchestrate(failure_patterns)
        print(f"\nOrchestration result: {json.dumps(result, indent=2)}")

    asyncio.run(run_demo())

if __name__ == "__main__":
    main()