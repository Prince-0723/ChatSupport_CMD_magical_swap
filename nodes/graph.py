"""
nodes/graph.py — Builds and runs the LangGraph state machine.

Flow:
    greeting → chat → [done?] → END
                              ↘ vendor_search → display_results → END
"""

from langgraph.graph import StateGraph, END

from .state import ChatState
from .greeting import greeting_node
from .chat import chat_node
from .vendor_search import vendor_search_node
from .display_results import display_results_node


def _route_after_chat(state: ChatState) -> str:
    """Conditional edge: go to vendor search if data collected, else END."""
    if state.get("done") or not state.get("extracted"):
        return END
    return "vendor_search"


def build_graph():
    """Compile and return the LangGraph app."""
    builder = StateGraph(ChatState)

    # Register nodes
    builder.add_node("greeting",        greeting_node)
    builder.add_node("chat",            chat_node)
    builder.add_node("vendor_search",   vendor_search_node)
    builder.add_node("display_results", display_results_node)

    # Entry point
    builder.set_entry_point("greeting")

    # Edges
    builder.add_edge("greeting", "chat")
    builder.add_conditional_edges("chat", _route_after_chat, {
        "vendor_search": "vendor_search",
        END: END,
    })
    builder.add_edge("vendor_search",   "display_results")
    builder.add_edge("display_results", END)

    app = builder.compile()

    # Convenience wrapper so main.py can call graph.run(...)
    class GraphRunner:
        def __init__(self, compiled):
            self._app = compiled

        def run(self, user: dict, session_id: int):
            initial_state: ChatState = {
                "user":       user,
                "session_id": session_id,
                "history":    [],
                "extracted":  None,
                "vendors":    None,
                "done":       False,
            }
            self._app.invoke(initial_state)

    return GraphRunner(app)
