"""Small runner to sanity-check debug_agents and basic routing."""
from debug_state import DebugSessionState, make_agent_state
from learning_database import LearningDatabase
import debug_agents.orchestrator_agent as orchestrator_agent
import debug_agents.parser_agent as parser_agent


def main():
    dbg = DebugSessionState(session_id='test-001', source_file='example.cpp2')
    dbg.error_context = {'message': 'Syntax error: unexpected token near template'}
    state = make_agent_state(dbg)

    # route using orchestrator heuristics
    cls = orchestrator_agent.route_to_specialist(state)
    print('Routed to:', cls)

    if cls == 'parser':
        state = parser_agent.parser_agent(state)
        print('Parser analysis results:', dbg.analysis_results)

    # learning DB test
    db = LearningDatabase('.test_learning_db.json')
    db.add_pattern({'type': 'syntax', 'pattern': 'unexpected token near template'})
    found = db.find_patterns('template')
    print('Learning DB found:', found)


if __name__ == '__main__':
    main()
