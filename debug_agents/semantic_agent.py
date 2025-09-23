from typing import Dict, Any

def semantic_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Semantic specialist: performs simple name-resolution heuristics.

    Minimal: checks for keywords like 'unknown' or 'undefined' in error messages
    and records recommendations.
    """
    debug_state = state.get("debug_state")
    err = getattr(debug_state, 'error_context', {}) if debug_state is not None else {}
    msg = err.get('message', '') if isinstance(err, dict) else ''
    note = 'semantic: no actionable hint'
    if isinstance(msg, str) and ('unknown' in msg.lower() or 'undefined' in msg.lower()):
        note = 'semantic: likely missing type or unresolved name; check imports and namespaces'
    analysis = getattr(debug_state, 'analysis_results', {})
    if isinstance(analysis, dict):
        analysis.setdefault('semantic', []).append({'note': note})
        try:
            debug_state.analysis_results = analysis
        except Exception:
            state['analysis_results'] = analysis
    state['next_agent'] = 'complete'
    state['analysis_complete'] = True
    return state
