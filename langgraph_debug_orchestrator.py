"""LangGraph Debug Orchestrator - lightweight, dependency-free skeleton

This module provides a create_cpp2_debug_graph() function that builds a
StateGraph-compatible object. If the real `langgraph` package is available
it can be integrated later; for now we provide a small fallback so the
rest of the repository can import and run basic checks without extra deps.
"""
from typing import Any, Dict
import os
import sys

# Require the real langgraph package. Do not fall back to stubs here -
# the project must use the real implementation to avoid "later"/stub modes.
try:
    from langgraph.graph import StateGraph, END  # type: ignore
    from langgraph.checkpoint.sqlite import SqliteSaver  # type: ignore
except Exception as e:
    raise ImportError(
        "langgraph is required by langgraph_debug_orchestrator.py but is not importable. "
        "Install the package (e.g. `pip install langgraph`) and ensure it's on PYTHONPATH. "
        f"Original error: {e}"
    )


from debug_state import AgentState, DebugSessionState

# Try to import agent handlers; if missing, register nodes without handlers but
# do not provide fallback behavior that pretends to be real.
def _import_agent(name: str):
    try:
        module = __import__(f"debug_agents.{name}", fromlist=[name])
        return getattr(module, f"{name}") if hasattr(module, name) else getattr(module, f"{name}_agent", None)
    except Exception:
        print(f"Warning: debug_agents.{name} not available; registering node without handler", file=sys.stderr)
        return None

parser_agent = _import_agent("parser_agent")
semantic_agent = _import_agent("semantic_agent")
codegen_agent = _import_agent("codegen_agent")
macro_agent = _import_agent("macro_agent")
performance_agent = _import_agent("performance_agent")
integration_agent = _import_agent("integration_agent")
orchestrator_agent = _import_agent("orchestrator_agent")


def create_cpp2_debug_graph(db_path: str = "debug_sessions.db"):
    """Create and return a compiled debug StateGraph.

    This function uses a SQLite-based checkpointer (or the fallback),
    registers a small set of agent nodes and a routing function.
    """
    # ensure folder exists
    db_dir = os.path.dirname(db_path) or "."
    os.makedirs(db_dir, exist_ok=True)

    # Use the real SqliteSaver implementation provided by langgraph
    checkpointer = SqliteSaver.from_conn_string(db_path)

    graph = StateGraph(AgentState, checkpointer=checkpointer)

    # Register nodes
    graph.add_node("orchestrator", orchestrator_agent)
    graph.add_node("parser_specialist", parser_agent)
    graph.add_node("semantic_specialist", semantic_agent)
    graph.add_node("codegen_specialist", codegen_agent)
    graph.add_node("macro_specialist", macro_agent)
    graph.add_node("performance_specialist", performance_agent)
    graph.add_node("integration_specialist", integration_agent)
    graph.add_node("human_review", None)

    # routing: orchestrator uses route_to_specialist from orchestrator_agent
    graph.add_conditional_edges("orchestrator", orchestrator_agent.route_to_specialist, {
        "parser": "parser_specialist",
        "semantic": "semantic_specialist",
        "codegen": "codegen_specialist",
        "macro": "macro_specialist",
        "performance": "performance_specialist",
        "integration": "integration_specialist",
        "human": "human_review",
        "complete": END,
    })

    return graph.compile()


if __name__ == "__main__":
    g = create_cpp2_debug_graph()
    print("Nodes registered:", list(g.nodes.keys()))
