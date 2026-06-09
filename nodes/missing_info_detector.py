"""
nodes/missing_info_detector.py — A new independent LangGraph node that detects missing required user information.
"""
import logging
from typing import TypedDict, Optional, Dict, Any
from nodes.state import ChatState

# Setup logger for this node
logger = logging.getLogger("nodes.missing_info_detector")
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

class MissingInformationState(TypedDict, total=False):
    """
    Keys that this module adds or expects in the LangGraph state.
    """
    missing_information: Optional[bool]
    missing_fields: Optional[list]

# ── LangGraph Node ────────────────────────────────────────────────────────────

def missing_information_detector_node(state: ChatState) -> Dict[str, Any]:
    """
    LangGraph node: MissingInformationDetector
    
    Responsibilities:
    1. Read user_profile and address_validation from graph state.
    2. Detect required missing fields (name, email, address, city, state, country).
    3. Return structured validation result:
       - {"missing_information": true, "missing_fields": [...]}
       - or {"missing_information": false}
    4. Does not call LLM.
    5. Updates state only.
    """
    logger.info("Starting MissingInformationDetector node execution.")
    
    # 1. Read user_profile and address_validation from state
    user_profile = state.get("user_profile")
    address_validation = state.get("address_validation") or {}
    
    # Fallback to the top-level user dict in state if user_profile is not populated
    if not user_profile and "user" in state and isinstance(state["user"], dict):
        user_profile = state["user"]
        
    # Fallback if address_validation is not set as a dict but address_valid/missing_fields are flat
    if not address_validation and ("address_valid" in state or "missing_fields" in state):
        address_validation = {
            "address_valid": state.get("address_valid"),
            "missing_fields": state.get("missing_fields") or []
        }
        
    missing = []
    
    if not user_profile:
        logger.warning("MissingInformationDetector: No user profile found in graph state. All required fields are missing.")
        return {
            "missing_information": True,
            "missing_fields": ["name", "email", "address", "city", "state", "country"]
        }
        
    try:
        # Check standard required fields: name, email
        for field in ["name", "email"]:
            val = user_profile.get(field)
            if not val or not str(val).strip():
                missing.append(field)
                
        # Check address components: address (street), city, state, country
        # We read address_validation missing fields to cross-reference address validation errors
        addr_missing = address_validation.get("missing_fields") or []
        
        # Check address (street)
        address_val = user_profile.get("address") or user_profile.get("street")
        if not address_val or not str(address_val).strip() or "street" in addr_missing or "address" in addr_missing:
            missing.append("address")
            
        # Check city
        city = user_profile.get("city")
        if not city or not str(city).strip() or "city" in addr_missing:
            missing.append("city")
            
        # Check state
        state_val = user_profile.get("state")
        if not state_val or not str(state_val).strip() or "state" in addr_missing:
            missing.append("state")
            
        # Check country
        country = user_profile.get("country")
        if not country or not str(country).strip() or "country" in addr_missing:
            missing.append("country")
            
        # Deduplicate missing fields preserving order
        seen = set()
        missing_clean = []
        for m in missing:
            if m not in seen:
                seen.add(m)
                missing_clean.append(m)
                
        if missing_clean:
            logger.info(f"MissingInformationDetector: Missing required fields: {missing_clean}")
            return {
                "missing_information": True,
                "missing_fields": missing_clean
            }
        else:
            logger.info("MissingInformationDetector: No missing required information.")
            return {
                "missing_information": False
            }
            
    except Exception as e:
        logger.error(f"MissingInformationDetector: Unexpected error in missing info detection: {e}", exc_info=True)
        # Safe fallback: report all fields as missing in case of exception
        return {
            "missing_information": True,
            "missing_fields": ["name", "email", "address", "city", "state", "country"]
        }
