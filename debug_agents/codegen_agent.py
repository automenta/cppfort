from typing import Dict, Any

def codegen_agent(state: Dict[str, Any]) -> Dict[str, Any]:
    """Code generation specialist: inspects analysis and provides formatting/fix hints.

    This skeletal implementation simply records a suggestion about checking
    emitted C++ output and formatting issues.
    """
    debug_state = state.get('debug_state')
    analysis = getattr(debug_state, 'analysis_results', {})
    suggestion = 'codegen: verify template lowering and include paths'
    if isinstance(analysis, dict):
        analysis.setdefault('codegen', []).append({'suggestion': suggestion})
        try:
            debug_state.analysis_results = analysis
        except Exception:
            state['analysis_results'] = analysis
    state['next_agent'] = 'complete'
    state['analysis_complete'] = True
    return state
