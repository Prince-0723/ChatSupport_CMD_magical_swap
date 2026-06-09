"""
nodes/state.py — Shared state that flows through the LangGraph graph.
"""

from typing import TypedDict, Optional


class ChatState(TypedDict):
    # User & session context
    user: dict
    session_id: int

    # Conversation history (OpenAI message format)
    history: list

    # Extracted booking data (set once AI returns collected JSON)
    extracted: Optional[dict]

    # Vendor results (set by vendor_search node)
    vendors: Optional[list]

    # Internal flag to stop the chat loop
    done: bool
