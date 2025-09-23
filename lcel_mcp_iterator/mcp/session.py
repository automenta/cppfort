"""MCP Session management with cpp2_mode and state persistence."""

import json
from typing import Dict, Any, Optional
from datetime import datetime
from lcel_mcp_iterator.trace.collector import TraceCollector

class MCPSession:
    """MCP Session for turn-taking with state and mode support."""
    def __init__(self, session_id: str, cpp2_mode: bool = False):
        self.session_id = session_id
        self.cpp2_mode = cpp2_mode
        self.state: Dict[str, Any] = {
            'mode': 'cpp2' if cpp2_mode else 'general',
            'agent_outputs': {},
            'traces': [],
            'turn_history': [],
            'start_time': datetime.utcnow().isoformat()
        }
        self.trace_collector = TraceCollector(session_id)
        self.current_turn = 0

    def add_turn(self, input_data: Dict[str, Any], output_data: Dict[str, Any], agent_name: str = "general"):
        """Add a turn to the session."""
        turn = {
            'turn_id': self.current_turn,
            'timestamp': datetime.utcnow().isoformat(),
            'agent': agent_name,
            'input': input_data,
            'output': output_data
        }
        self.state['turn_history'].append(turn)
        self.current_turn += 1

        # If cpp2_mode, add to traces
        if self.cpp2_mode:
            trace = self.trace_collector.create_trace_unit(
                agent_id=agent_name,
                trace_type="decision" if 'decision' in output_data else "analysis",
                content=json.dumps(output_data),
                metadata=input_data
            )
            self.state['traces'].append(trace.model_dump())

    def get_state(self) -> Dict[str, Any]:
        """Get current session state."""
        state_copy = self.state.copy()
        state_copy['traces'] = [t.model_dump() for t in self.state['traces']] if 'traces' in state_copy else []
        return state_copy

    def update_state(self, key: str, value: Any):
        """Update session state."""
        self.state[key] = value

    def persist_state(self, path: str):
        """Persist state to JSON file."""
        with open(path, 'w') as f:
            json.dump(self.get_state(), f, default=str, indent=2)

    @classmethod
    def load_state(cls, session_id: str, state_path: str, cpp2_mode: bool = False):
        """Load session from JSON."""
        try:
            with open(state_path, 'r') as f:
                state = json.load(f)
            session = cls(session_id, cpp2_mode)
            session.state = state
            session.current_turn = len(state.get('turn_history', []))
            return session
        except FileNotFoundError:
            return cls(session_id, cpp2_mode)

    async def run_turn(self, input_data: Dict[str, Any], agent_name: str = "general") -> Dict[str, Any]:
        """Run a turn (placeholder for orchestrator integration)."""
        # Placeholder; real implementation in orchestrator
        output = {"response": "Mock output", "status": "success"}
        self.add_turn(input_data, output, agent_name)
        return output

    def get_traces(self):
        """Get session traces."""
        return self.trace_collector.get_session_traces()

# Example usage
if __name__ == "__main__":
    session = MCPSession("example_session", cpp2_mode=True)
    session.add_turn({"query": "test input"}, {"result": "test output"}, "test_agent")
    print(session.get_state())
    session.persist_state("example_session.json")