"""Debug agents package - lightweight skeleton implementations for LangGraph orchestration.

Each module exposes a callable named after the module (e.g., `parser_agent`) so
`langgraph_debug_orchestrator._import_agent()` can import and register handlers.

These are intentionally minimal, deterministic implementations suitable for tests
and as a starting point for real agent logic.
"""

__all__ = [
    "parser_agent",
    "semantic_agent",
    "codegen_agent",
    "macro_agent",
    "performance_agent",
    "integration_agent",
    "orchestrator_agent",
]
