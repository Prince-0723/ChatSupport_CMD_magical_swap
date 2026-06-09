"""
nodes/user_context_retriever.py — A new independent LangGraph node that retrieves user context.
"""
import os
import logging
from typing import TypedDict, Optional, Dict, Any
from nodes.state import ChatState
from user_db import get_user_service

# Setup logger for this node
logger = logging.getLogger("nodes.user_context_retriever")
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

# ── State Schema Updates ──────────────────────────────────────────────────────

class UserContextState(TypedDict, total=False):
    """
    Keys that this module adds or expects in the LangGraph state.
    """
    user_id: Optional[str]        # Target user_id to query
    user_profile: Optional[dict]   # Retrieved user profile dict (null values if not found)
    profile_found: bool            # Flag showing if user was found in dummy db

# ── LangGraph Node ────────────────────────────────────────────────────────────

def user_context_retriever_node(state: ChatState) -> Dict[str, Any]:
    """
    LangGraph node: UserContextRetriever
    
    Responsibilities:
    1. Receive user_id from graph state (or fallback to state['user']['id']).
    2. Query the database via user_db service layer.
    3. Return updated state with 'user_profile' and 'profile_found'.
    4. If not found or error occurs, return null values for profile fields.
    5. Runs without calling any LLM.
    """
    logger.info(f"UserContextRetriever: Node state keys: {list(state.keys())}")
    # 1. Receive user_id from state
    # We support direct state['user_id'] or fallback to nested state['user']['id'] or state['user']['user_id']
    user_id = state.get("user_id")
    logger.info(f"UserContextRetriever: state.get('user_id') = {user_id}")
    if not user_id and "user" in state and isinstance(state["user"], dict):
        raw_id = state["user"].get("id") or state["user"].get("user_id")
        if raw_id is not None:
            user_id = str(raw_id)
            
    # Default null profile structure in case of absence/errors
    null_profile = {
        "user_id": user_id,
        "name": None,
        "email": None,
        "phone": None,
        "address": None,
        "city": None,
        "state": None,
        "country": None,
        "pincode": None,
        "pan": None,
        "created_at": None
    }
    
    if not user_id:
        logger.warning("UserContextRetriever: No user_id found in graph state. Returning null profile.")
        return {
            "user_profile": null_profile,
            "profile_found": False
        }
        
    try:
        logger.info(f"UserContextRetriever: Querying dummy database for user_id: {user_id}")
        service = get_user_service()
        response = service.fetch_user_profile(user_id)
        
        if response.get("success") is True:
            profile_data = response.get("data", {})
            logger.info(f"UserContextRetriever: Successfully found profile for user_id: {user_id}")
            return {
                "user_profile": profile_data,
                "profile_found": True
            }
        else:
            logger.warning(f"UserContextRetriever: Profile query unsuccessful for user_id: {user_id}. Reason: {response.get('message')}")
            # Ensure user_id is populated in the null profile
            null_profile["user_id"] = user_id
            return {
                "user_profile": null_profile,
                "profile_found": False
            }
            
    except Exception as e:
        logger.error(f"UserContextRetriever: Unexpected error retrieving context for user_id {user_id}: {e}", exc_info=True)
        null_profile["user_id"] = user_id
        return {
            "user_profile": null_profile,
            "profile_found": False
        }
