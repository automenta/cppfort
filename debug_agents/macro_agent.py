from typing import Dict, Any

def macro_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Macro specialist: checks for macro/preprocessor related hints.

    Minimal behavior: if the error mentions 'macro' or 'preprocess', note it.
    """
    debug_state = state.get('debug_state')
    err = getattr(debug_state, 'error_context', {}) if debug_state is not None else {}
    msg = err.get('message', '') if isinstance(err, dict) else ''
    note = 'macro: no macro-related hints'
    if isinstance(msg, str) and ('macro' in msg.lower() or 'preprocess' in msg.lower()):
        note = 'macro: suspected macro expansion issue; inspect macro definitions and include order'
    analysis = getattr(debug_state, 'analysis_results', {})
    if isinstance(analysis, dict):
        analysis.setdefault('macro', []).append({'note': note})
        try:
            debug_state.analysis_results = analysis
        except Exception:
            state['analysis_results'] = analysis
    state['next_agent'] = 'complete'
    state['analysis_complete'] = True
    return state
