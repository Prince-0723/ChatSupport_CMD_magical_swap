"""
nodes/tools.py — Independent tool definitions and their LangGraph node wrappers.
"""
import datetime
import hashlib
import logging
from typing import Dict, Any, Optional
from langchain_core.tools import tool

# Setup logger for tools
logger = logging.getLogger("nodes.tools")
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

# ── Tool Definitions ──────────────────────────────────────────────────────────

@tool
def get_current_time_tool() -> str:
    """
    Returns the current date and time in ISO 8601 format.
    
    This is an independent tool that retrieves the live local system timestamp.
    """
    now_str = datetime.datetime.now().isoformat()
    logger.info(f"get_current_time_tool: Executed. Result: {now_str}")
    return now_str

@tool
def get_user_location_tool(user_id: str) -> Dict[str, Any]:
    """
    Retrieves the geo-location of a given user based on their user_id.
    
    This is an independent tool. It returns latitude, longitude, city, and country details.
    """
    logger.info(f"get_user_location_tool: Querying location for user: {user_id}")
    # Mock profiles database locations
    mock_locations = {
        "USR001": {"latitude": 19.0760, "longitude": 72.8777, "city": "Mumbai", "country": "India"},
        "USR002": {"latitude": 12.9716, "longitude": 77.5946, "city": "Bengaluru", "country": "India"},
        "USR003": {"latitude": 28.7041, "longitude": 77.1025, "city": "Delhi", "country": "India"}
    }
    
    res = mock_locations.get(user_id, {
        "latitude": 28.6139,
        "longitude": 77.2090,
        "city": "Delhi",
        "country": "India"
    })
    logger.info(f"get_user_location_tool: Result: {res}")
    return res

@tool
def geocode_address_tool(address: str, city: str, state: str, country: str) -> Dict[str, Any]:
    """
    Geocodes a street address, city, state, and country into coordinates (latitude, longitude).
    
    This is an independent tool. It returns the coordinates and a formatted address.
    """
    logger.info(f"geocode_address_tool: Geocoding combined query: '{address}, {city}, {state}, {country}'")
    
    # Generate stable, reproducible coordinates using hashing to mock geocoding
    combined = f"{address.lower().strip()},{city.lower().strip()},{state.lower().strip()},{country.lower().strip()}"
    h = int(hashlib.md5(combined.encode()).hexdigest(), 16)
    
    # Deterministic map within India bounding box
    lat = 8.0 + (h % 300000) / 10000.0  # 8.0 to 38.0
    lon = 68.0 + ((h // 300000) % 300000) / 10000.0  # 68.0 to 98.0
    
    res = {
        "latitude": round(lat, 4),
        "longitude": round(lon, 4),
        "formatted_address": f"{address.strip()}, {city.strip()}, {state.strip()}, {country.strip()}"
    }
    logger.info(f"geocode_address_tool: Result: {res}")
    return res

# ── LangGraph Node Wrappers ───────────────────────────────────────────────────

def current_time_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph Node Wrapper for Current Time Tool.
    
    Reads from the state (none required) and updates the 'current_time' key in the state.
    """
    logger.info("Executing current_time_node wrapper.")
    val = get_current_time_tool.invoke({})
    return {"current_time": val}

def user_location_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph Node Wrapper for User Location Tool.
    
    Reads 'user_id' from the state, runs the tool, and updates the 'user_location' key in the state.
    """
    logger.info("Executing user_location_node wrapper.")
    user_id = state.get("user_id")
    
    # Fallback checks
    if not user_id and "user" in state and isinstance(state["user"], dict):
        user_id = state["user"].get("id") or state["user"].get("user_id")
        
    if not user_id and "user_profile" in state and isinstance(state["user_profile"], dict):
        user_id = state["user_profile"].get("user_id")
        
    if not user_id:
        user_id = "USR_DEFAULT"
        logger.warning(f"user_location_node: No user_id found in state. Falling back to '{user_id}'")
        
    val = get_user_location_tool.invoke({"user_id": user_id})
    return {"user_location": val}

def address_geocoding_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph Node Wrapper for Geocoding Tool.
    
    Extracts address components from graph state and geocodes them.
    Updates the 'geocoded_location' key in the state.
    """
    logger.info("Executing address_geocoding_node wrapper.")
    profile = state.get("user_profile") or {}
    collected = state.get("collected_user_information") or {}
    state_user = state.get("user") or {}
    
    if not isinstance(profile, dict):
        profile = {}
    if not isinstance(collected, dict):
        collected = {}
    if not isinstance(state_user, dict):
        state_user = {}

    address = profile.get("address") or collected.get("address") or state_user.get("address") or ""
    city = profile.get("city") or collected.get("city") or state_user.get("city") or ""
    state_val = profile.get("state") or collected.get("state") or state_user.get("state") or ""
    country = profile.get("country") or collected.get("country") or state_user.get("country") or ""
    
    val = geocode_address_tool.invoke({
        "address": address,
        "city": city,
        "state": state_val,
        "country": country
    })
    return {"geocoded_location": val}
