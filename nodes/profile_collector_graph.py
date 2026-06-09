"""
nodes/profile_collector_graph.py — Builds and compiles the LangGraph profile collector loop.
"""
import logging
from typing import TypedDict, Optional, Dict, Any, List
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from nodes.user_context_retriever import user_context_retriever_node
from nodes.address_validator import address_validator_node
from nodes.missing_info_detector import missing_information_detector_node
from nodes.missing_field_question_generator import (
    missing_field_question_generator_node
)
from user_db import get_user_service

logger = logging.getLogger("nodes.profile_collector_graph")
if not logger.handlers:
    import sys
    handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter(
        '[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False

# ── Extended Graph State Schema ────────────────────────────────────────────────

class ExtendedChatState(TypedDict):
    """
    Flat graph state schema declaring all ChatState keys and context retriever,
    validator, and collector keys to ensure they are preserved during graph execution.
    """
    # Original ChatState keys
    user: dict
    session_id: int
    history: list
    extracted: Optional[dict]
    vendors: Optional[list]
    done: bool

    # Custom loop validation keys (using Optional to allow None/missing on initialization)
    user_id: Optional[str]
    user_profile: Optional[dict]
    profile_found: Optional[bool]
    address_valid: Optional[bool]
    address_validation: Optional[dict]
    missing_information: Optional[bool]
    missing_fields: Optional[list]
    requires_user_input: Optional[bool]
    questions: Optional[List[str]]
    user_input: Optional[str]

# ── New Nodes ─────────────────────────────────────────────────────────────────

def wait_for_user_input_node(state: ExtendedChatState) -> Dict[str, Any]:
    """
    WaitForUserInput node:
    This node is a placeholder that receives user input. Because the graph compiles with
    interrupt_before=['wait_for_user_input'], execution halts right before this node is reached.
    When resumed after an update_state call, the node executes and proceeds to update_profile.
    """
    logger.info("WaitForUserInput: Paused state resumed. User input received.")
    return {}

def update_profile_node(state: ExtendedChatState) -> Dict[str, Any]:
    """
    UpdateProfile node:
    Reads 'user_input' and the first field in 'missing_fields'.
    Updates the database record via UserService and returns updated state clearing 'user_input'.
    """
    logger.info("UpdateProfile: Processing user input to update database.")
    user_id = state.get("user_id")
    if not user_id and "user" in state and isinstance(state["user"], dict):
        user_id = state["user"].get("id") or state["user"].get("user_id")
        
    user_input = state.get("user_input")
    missing_fields = state.get("missing_fields") or []
    
    if not user_id:
        logger.warning("UpdateProfile: No user_id available to update profile.")
        return {"user_input": None}
        
    if not user_input:
        logger.warning("UpdateProfile: No user_input value available to write.")
        return {"user_input": None}
        
    if not missing_fields:
        logger.warning("UpdateProfile: No missing fields detected to map user input to.")
        return {"user_input": None}
        
    # Map first missing field to update
    field_to_update = missing_fields[0]
    
    try:
        service = get_user_service()
        response = service.update_user_profile(user_id, field_to_update, user_input)
        if response.get("success") is True:
            logger.info(f"UpdateProfile: Successfully updated field '{field_to_update}' to '{user_input}' for user '{user_id}'.")
        else:
            logger.error(f"UpdateProfile: Service failed to update profile: {response.get('message')}")
    except Exception as e:
        logger.error(f"UpdateProfile: Unexpected database error updating field: {e}", exc_info=True)
        
    # Clear user_input in state so it doesn't get re-applied in next loops
    return {
        "user_input": None
    }

# ── Routing Logic ─────────────────────────────────────────────────────────────

def route_profile_collector(state: ExtendedChatState) -> str:
    """
    Conditional edge router:
    If requires_user_input is True, go to wait_for_user_input.
    Otherwise, go to END.
    """
    if state.get("requires_user_input") is True:
        return "wait_for_user_input"
    return END

# ── Node Wrappers to Prevent LangGraph Type Key-Filtering ─────────────────────

def wrapped_user_context_retriever_node(state: ExtendedChatState) -> Dict[str, Any]:
    return user_context_retriever_node(state)

def wrapped_address_validator_node(state: ExtendedChatState) -> Dict[str, Any]:
    return address_validator_node(state)

def wrapped_missing_information_detector_node(state: ExtendedChatState) -> Dict[str, Any]:
    return missing_information_detector_node(state)

def wrapped_missing_field_question_generator_node(state: ExtendedChatState) -> Dict[str, Any]:
    return missing_field_question_generator_node(state)

# ── Graph Builder ─────────────────────────────────────────────────────────────

def build_profile_collector_graph():
    """
    Compile and return the complete Profile Collector loop graph.
    """
    builder = StateGraph(ExtendedChatState)
    
    # Register all nodes
    builder.add_node("user_context_retriever",           wrapped_user_context_retriever_node)
    builder.add_node("address_validator",               wrapped_address_validator_node)
    builder.add_node("missing_information_detector",     wrapped_missing_information_detector_node)
    builder.add_node("missing_field_question_generator", wrapped_missing_field_question_generator_node)
    builder.add_node("wait_for_user_input",              wait_for_user_input_node)
    builder.add_node("update_profile",                   update_profile_node)
    
    # Set entry point
    builder.set_entry_point("user_context_retriever")
    
    # Static edges
    builder.add_edge("user_context_retriever", "address_validator")
    builder.add_edge("address_validator", "missing_information_detector")
    builder.add_edge("missing_information_detector", "missing_field_question_generator")
    
    # Conditional edge routing after question generator
    builder.add_conditional_edges("missing_field_question_generator", route_profile_collector, {
        "wait_for_user_input": "wait_for_user_input",
        END: END
    })
    
    # Loop back edge sequence
    builder.add_edge("wait_for_user_input", "update_profile")
    builder.add_edge("update_profile", "user_context_retriever")
    
    # Setup MemorySaver checkpointer for Human-In-The-Loop support
    memory = MemorySaver()
    
    # Compile with interruption config
    app = builder.compile(
        checkpointer=memory,
        interrupt_before=["wait_for_user_input"]
    )
    
    return app
