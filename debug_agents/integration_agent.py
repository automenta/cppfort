from typing import Dict, Any

def integration_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Integration specialist: suggests build/toolchain troubleshooting steps.

    Minimal behavior: inspect error_context for 'linker', 'compile', or 'missing' hints.
    """
    debug_state = state.get('debug_state')
    err = getattr(debug_state, 'error_context', {}) if debug_state is not None else {}
    msg = err.get('message', '') if isinstance(err, dict) else ''
    note = 'integration: no build/toolchain hints'
    if isinstance(msg, str) and any(k in msg.lower() for k in ('link', 'ld', 'compile', 'missing', 'undefined reference')):
        note = 'integration: possible build/linker or missing dependency issue; verify build logs and include paths'
    analysis = getattr(debug_state, 'analysis_results', {})
    if isinstance(analysis, dict):
        analysis.setdefault('integration', []).append({'note': note})
        try:
            debug_state.analysis_results = analysis
        except Exception:
            state['analysis_results'] = analysis
    state['next_agent'] = 'complete'
    state['analysis_complete'] = True
    return state
