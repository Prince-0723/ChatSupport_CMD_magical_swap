"""
nodes/address_validator.py — A new independent LangGraph node that validates address completeness.
"""
import logging
from typing import TypedDict, Optional, Dict, Any
from nodes.state import ChatState
from utils.address_validation import validate_address_completeness, validate_geo_location

# Setup logger for this node
logger = logging.getLogger("nodes.address_validator")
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

class AddressValidationState(TypedDict, total=False):
    """
    Keys that this module adds or expects in the LangGraph state.
    """
    address_valid: Optional[bool]
    missing_fields: Optional[list]
    address_validation: Optional[dict]

# ── LangGraph Node ────────────────────────────────────────────────────────────

def address_validator_node(state: ChatState) -> Dict[str, Any]:
    """
    LangGraph node: AddressValidator
    
    Responsibilities:
    1. Read address / user_profile from graph state.
    2. Validate completeness of address, city, state, country, pincode.
    3. Validate geo-location coordinates.
    4. Return structured validation result (address_valid, missing_fields, address_validation).
    5. Does not call LLM.
    6. Updates state only.
    """
    logger.info("Starting AddressValidator node execution.")
    
    # 1. Read user profile from state
    # Fallback to the top-level user dict in state if user_profile is not populated
    user_profile = state.get("user_profile")
    if not user_profile and "user" in state and isinstance(state["user"], dict):
        user_profile = state["user"]
        
    if not user_profile:
        logger.warning("AddressValidator: No user profile found in graph state. Marking address as invalid.")
        default_fail = {
            "address_valid": False,
            "missing_fields": ["street", "city", "state", "country", "pincode"]
        }
        return {
            **default_fail,
            "address_validation": default_fail
        }
        
    try:
        # 2. Perform completeness validation
        validation_res = validate_address_completeness(user_profile)
        
        # 3. Perform geo-location validation
        geo_res = validate_geo_location(user_profile)
        
        # Combine completeness and geo results
        combined_res = {
            "address_valid": validation_res["address_valid"] and geo_res.get("geo_valid", True),
            "missing_fields": validation_res["missing_fields"],
            **geo_res
        }
        
        logger.info(f"AddressValidator: Validation result: {combined_res}")
        return {
            "address_valid": combined_res["address_valid"],
            "missing_fields": combined_res["missing_fields"],
            "address_validation": combined_res
        }
        
    except Exception as e:
        logger.error(f"AddressValidator: Unexpected error in address validation: {e}", exc_info=True)
        default_fail = {
            "address_valid": False,
            "missing_fields": ["street", "city", "state", "country", "pincode"]
        }
        return {
            **default_fail,
            "address_validation": default_fail
        }
