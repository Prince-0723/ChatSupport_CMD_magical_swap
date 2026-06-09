"""
nodes/context_assembler.py — A new independent LangGraph node that prepares and normalizes the final context dictionary.
"""
import logging
from typing import Dict, Any

# Setup logger for ContextAssembler
logger = logging.getLogger("nodes.context_assembler")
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

# ── LangGraph Node ────────────────────────────────────────────────────────────

def context_assembler_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph Node: ContextAssembler
    
    Responsibilities:
    1. Read 'user_profile', 'validated_address', 'location_data', and 'time_data' from the state.
    2. Fallback to common alternative state keys (e.g. 'address_validation', 'user_location', 'geocoded_location', 'current_time').
    3. Aggregate all fields, normalize string whitespaces, and remove all None and empty string values.
    4. Return the aggregated information structured under a single "context" key.
    5. Does not call LLM.
    """
    logger.info("Starting ContextAssembler node execution.")

    # 1. Read input dictionaries and fallbacks
    profile = state.get("user_profile") or {}
    validated_address = state.get("validated_address") or state.get("address_validation") or {}
    location_data = state.get("location_data") or state.get("user_location") or state.get("geocoded_location") or {}
    time_data = state.get("time_data") or state.get("current_time") or ""

    # Enforce dictionary structures
    if not isinstance(profile, dict):
        profile = {}
    if not isinstance(validated_address, dict):
        validated_address = {}
    if not isinstance(location_data, dict):
        location_data = {}

    context = {}

    # 2. Extract profile fields
    for field in ["name", "email", "phone", "pan", "created_at"]:
        val = profile.get(field)
        if val is not None:
            context[field] = val

    # 3. Extract address fields (handling aliases like street/address)
    address_mappings = {
        "address": ["address", "street"],
        "city": ["city"],
        "state": ["state"],
        "country": ["country"],
        "pincode": ["pincode"]
    }
    
    for target_key, candidate_keys in address_mappings.items():
        val = None
        for cand in candidate_keys:
            val = validated_address.get(cand)
            if val is not None:
                break
        if val is not None:
            context[target_key] = val

    # 4. Extract location fields
    for field in ["latitude", "longitude"]:
        val = location_data.get(field)
        if val is not None:
            context[field] = val

    # Fallback to merge city/country from location_data if not populated in address validation
    for field in ["city", "country"]:
        if field not in context or context[field] is None or context[field] == "":
            val = location_data.get(field)
            if val is not None:
                context[field] = val

    # 5. Extract time fields
    if time_data:
        context["current_time"] = time_data

    # 6. Normalize (whitespace strip) and filter out None / empty strings
    cleaned_context = {}
    for k, v in context.items():
        if v is None:
            continue
        
        if isinstance(v, str):
            trimmed = v.strip()
            if trimmed != "":
                cleaned_context[k] = trimmed
        elif isinstance(v, dict):
            # Recursively normalize dictionary elements
            sub_dict = {}
            for sk, sv in v.items():
                if sv is None:
                    continue
                if isinstance(sv, str):
                    s_trimmed = sv.strip()
                    if s_trimmed != "":
                        sub_dict[sk] = s_trimmed
                else:
                    sub_dict[sk] = sv
            if sub_dict:
                cleaned_context[k] = sub_dict
        else:
            cleaned_context[k] = v

    logger.info(f"ContextAssembler successfully assembled: {cleaned_context}")
    return {
        "context": cleaned_context
    }
