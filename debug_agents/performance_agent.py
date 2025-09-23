from typing import Dict, Any

def performance_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Performance specialist: heuristic checks for expensive constructs.

    This lightweight version checks for hints in the error_context and records
    a performance-focused recommendation.
    """
    debug_state = state.get('debug_state')
    analysis = getattr(debug_state, 'analysis_results', {})
    note = 'performance: no obvious hot-spot identified'
    err = getattr(debug_state, 'error_context', {}) if debug_state is not None else {}
    msg = err.get('message', '') if isinstance(err, dict) else ''
    if isinstance(msg, str) and ('timeout' in msg.lower() or 'slow' in msg.lower()):
        note = 'performance: observed timeout/slow symptoms; consider profile-guided analysis'
    if isinstance(analysis, dict):
        analysis.setdefault('performance', []).append({'note': note})
        try:
            debug_state.analysis_results = analysis
        except Exception:
            state['analysis_results'] = analysis
    state['next_agent'] = 'complete'
    state['analysis_complete'] = True
    return state
