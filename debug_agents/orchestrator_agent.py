from typing import Dict, Any

def orchestrator_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Orchestrator agent placeholder.

    For LangGraph routing we expose `route_to_specialist` as a function that
    accepts the AgentState-like dict and returns a string classification.
    """
    # Not used as a node body directly here; we provide the routing helper below.
    state['next_agent'] = 'complete'
    state['analysis_complete'] = True
    return state


def route_to_specialist(state: Dict[str, Any]) -> str:
    """Simple deterministic classification used by the orchestrator.

    This uses shallow heuristics on `state['debug_state'].error_context.message`.
    """
    debug_state = state.get('debug_state')
    err = getattr(debug_state, 'error_context', {}) if debug_state is not None else {}
    msg = err.get('message', '') if isinstance(err, dict) else ''
    msg_l = msg.lower() if isinstance(msg, str) else ''
    if 'syntax' in msg_l or 'parse' in msg_l:
        return 'parser'
    if 'unknown' in msg_l or 'undefined' in msg_l or 'type' in msg_l:
        return 'semantic'
    if 'template' in msg_l or 'lowering' in msg_l or 'emit' in msg_l:
        return 'codegen'
    if 'macro' in msg_l or 'preprocess' in msg_l:
        return 'macro'
    if 'timeout' in msg_l or 'slow' in msg_l or 'perf' in msg_l:
        return 'performance'
    if 'link' in msg_l or 'ld' in msg_l or 'missing' in msg_l:
        return 'integration'
    # default to human review for uncertain cases
    return 'human'
