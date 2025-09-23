from typing import Dict, Any

def parser_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Simple parser specialist: analyze error context and add notes.

    This is a deterministic, dependency-free implementation that inspects
    `state['debug_state'].error_context` and appends a minimal analysis.
    """
    debug_state = state.get("debug_state")
    analysis = debug_state.analysis_results if hasattr(debug_state, 'analysis_results') else {}
    # Minimal heuristic: if 'syntax' in message -> parser
    err = debug_state.error_context if hasattr(debug_state, 'error_context') else {}
    msg = err.get('message', '') if isinstance(err, dict) else ''
    note = "parser: no obvious syntax hint"
    if isinstance(msg, str) and ("syntax" in msg.lower() or "parse" in msg.lower()):
        note = "parser: detected syntax-like error; recommend parse-focused analysis"
    # Append into analysis_results under 'parser'
    if isinstance(analysis, dict):
        analysis.setdefault('parser', []).append({'note': note})
    else:
        # fallback into a dict
        analysis = {'parser': [{'note': note}]}
    # Attach back to debug_state if possible
    try:
        debug_state.analysis_results = analysis
    except Exception:
        state['analysis_results'] = analysis
    # set next agent as complete by default
    state['next_agent'] = 'complete'
    state['analysis_complete'] = True
    return state
