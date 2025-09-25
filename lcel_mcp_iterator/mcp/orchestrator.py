"""MCP Orchestrator for sequencing agents in cpp2 debugging flows."""

from typing import List, Dict, Any, Optional
from lcel_mcp_iterator.agents.regression_agent import RegressionHypothesis
from lcel_mcp_iterator.trace.schemas import TraceUnit
from lcel_mcp_iterator.agents.regression_agent import RegressionAgent

import asyncio
from typing import List, Dict, Any, Optional
from lcel_mcp_iterator.lcel.chains import registry, cpp2_debug_chain
from lcel_mcp_iterator.mcp.session import MCPSession
from lcel_mcp_iterator.trace.collector import TraceCollector
from lcel_mcp_iterator.agents.regression_agent import RegressionAgent

import time
from types import SimpleNamespace
from enum import Enum
from dataclasses import dataclass

class BuildStrategy(Enum):
    """Simple build strategy enumeration."""
    DEFAULT = "default"

@dataclass
class BuildResult:
    """Result of a build iteration."""
    success: bool
    strategy: BuildStrategy
    duration: float
    analysis_confidence: float
    error_message: str = ""
    recommendations: list = None

class Cpp2Orchestrator:
    """Orchestrator for Cpp2 regression debugging flows."""
    def __init__(self, session: MCPSession):
        """Initialize orchestrator with a session."""
        self.session = session
        self.trace_collector = session.trace_collector
        self.regression_agent = RegressionAgent()
        self.sequences = {
            'regression_flow': ['parser', 'emitter', 'regression'],
            'ast_diagnosis': ['parser'],
            'emission_fix': ['emitter'],
            'full_debug': ['parser', 'emitter', 'regression']
        }
        # Simple state tracking for CLI compatibility
        self.state = SimpleNamespace(value="initialized")
        self.session = session
        self.trace_collector = session.trace_collector
        self.regression_agent = RegressionAgent()
        self.sequences = {
            'regression_flow': ['parser', 'emitter', 'regression'],
            'ast_diagnosis': ['parser'],
            'emission_fix': ['emitter'],
            'full_debug': ['parser', 'emitter', 'regression']
        }

    async def start(self):
        """Start the orchestrator – set state to ready."""
        self.state.value = "ready"
        return

    async def stop(self):
        """Stop the orchestrator – set state to stopped."""
        self.state.value = "stopped"
        return

    async def run_build_iteration(self, target: str, max_iterations: int = 10, session_id: Optional[str] = None) -> BuildResult:
        """Placeholder build iteration implementation."""
        # Simulate a quick iteration
        start = time.time()
        # No actual work – immediately succeed
        duration = time.time() - start
        return BuildResult(
            success=True,
            strategy=BuildStrategy.DEFAULT,
            duration=duration,
            analysis_confidence=1.0,
            error_message="",
            recommendations=[]
        )

    def get_status(self) -> dict:
        """Return a simple status dictionary for CLI status command."""
        uptime = time.time() - getattr(self.session, "start_time", time.time())
        return {
            "state": self.state.value,
            "running": self.state.value == "ready",
            "uptime": uptime,
            "current_target": getattr(self.session, "current_target", None),
            "iteration_count": getattr(self.session, "iteration_count", 0),
            "success_rate": 1.0,
            "total_iterations": getattr(self.session, "iteration_count", 0),
            "successful_iterations": getattr(self.session, "iteration_count", 0),
            "component_status": {}
        }

    async def run_sequence(self, sequence_name: str, input_trace: Optional[TraceUnit] = None, regression_id: Optional[str] = None) -> Dict[str, Any]:
        """Run a predefined agent sequence."""
        if sequence_name not in self.sequences:
            raise ValueError(f"Unknown sequence: {sequence_name}")
        
        sequence = self.sequences[sequence_name]
        outputs = {}
        
        current_trace = input_trace or await self.trace_collector.create_trace_unit(
            agent_id="orchestrator",
            trace_type="orchestration",
            content=f"Starting {sequence_name} sequence"
        )
        
        try:
            # Run agents in sequence
            for agent_name in sequence:
                agent_outputs = await self._run_agent(agent_name, current_trace, regression_id)
                outputs[agent_name] = agent_outputs
                
                # Update trace with outputs
                current_trace.add_metadata(f"{agent_name}_outputs", agent_outputs)
                await self.trace_collector.collect_trace(current_trace)
                
                # Persist session state
                self.session.update_state('agent_outputs', outputs)
            
            # If regression in sequence, run validation
            if 'regression' in sequence and regression_id:
                await self._run_validation(outputs.get('regression', []), current_trace)
            
            return outputs
        except Exception as e:
            # Error handling: Log and fallback
            error_trace = await self.trace_collector.create_trace_unit(
                agent_id="orchestrator",
                trace_type="error",
                content=f"Sequence {sequence_name} failed: {str(e)}"
            )
            await self.trace_collector.collect_trace(error_trace)
            self.session.add_turn({"sequence": sequence_name}, {"error": str(e)}, "orchestrator")
            raise

    async def _run_agent(self, agent_name: str, trace: TraceUnit, regression_id: Optional[str] = None) -> Any:
        """Run a specific agent."""
        agent = registry.get_agent(agent_name)
        if not agent:
            raise ValueError(f"Agent {agent_name} not registered")
        
        if agent_name == 'regression' and regression_id:
            return await agent.generate_hypotheses(regression_id, trace)
        elif agent_name == 'parser':
            return await agent.diagnose_ast(trace)
        elif agent_name == 'emitter':
            return await agent.analyze_emissions(trace)
        else:
            # Fallback for unknown
            return {"error": "Unknown agent"}

    async def _run_validation(self, hypotheses: List[RegressionHypothesis], trace: TraceUnit):
        """Run validation after regression hypotheses."""
        if not hypotheses:
            return
        
        # Test top hypothesis (simplified; full in agent)
        top_hyp = hypotheses[0]
        results = await self.regression_agent.test_hypotheses([top_hyp], trace)
        trace.add_metadata("validation_results", results)
        await self.trace_collector.collect_trace(trace)

    def get_available_sequences(self) -> Dict[str, List[str]]:
        """Get available sequences."""
        return self.sequences

    async def run_full_regression_flow(self, regression_id: str) -> Dict[str, Any]:
        """Run full cpp2 regression debugging flow."""
        if not self.session.cpp2_mode:
            raise ValueError("cpp2_mode must be enabled for regression flow")
        
        # Create initial trace for regression
        initial_trace = await self.trace_collector.create_trace_unit(
            agent_id="orchestrator",
            trace_type="regression_start",
            content=f"Starting regression debug for {regression_id}",
            metadata={"regression_id": regression_id}
        )
        
        outputs = await self.run_sequence('full_debug', initial_trace, regression_id)
        self.session.add_turn({"regression_id": regression_id}, outputs, "orchestrator")
        return outputs

# Example usage
async def example_orchestration():
    session = MCPSession("orchestrator_test", cpp2_mode=True)
    orchestrator = Cpp2Orchestrator(session)
    
    # Run sequence
    outputs = await orchestrator.run_full_regression_flow("sample_reg_001")
    print(outputs)
    
    # Persist
    session.persist_state("test_session.json")

# Alias for compatibility with main entrypoint
MCPIteratorOrchestrator = Cpp2Orchestrator
if __name__ == "__main__":
    asyncio.run(example_orchestration())