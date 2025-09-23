from dataclasses import dataclass, field
from typing import Any, Dict, List


@dataclass
class DebugSessionState:
    session_id: str = "unnamed"
    source_file: str = ""
    error_context: Dict[str, Any] = field(default_factory=dict)
    cpp2_source: str = ""
    analysis_results: Dict[str, Any] = field(default_factory=dict)
    agent_handoffs: List[Dict[str, Any]] = field(default_factory=list)
    confidence_scores: Dict[str, float] = field(default_factory=dict)
    successful_fixes: List[Dict[str, Any]] = field(default_factory=list)


# AgentState is represented as a plain dict in our lightweight runtime, but
# this helper factory returns a suitable baseline state dict.
def make_agent_state(debug_state: DebugSessionState) -> Dict[str, Any]:
    return {
        'messages': [],
        'debug_state': debug_state,
        'next_agent': '',
        'analysis_complete': False,
        'human_input_required': False,
    }
