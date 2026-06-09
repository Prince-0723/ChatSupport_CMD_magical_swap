"""
utils/address_validation.py — Utilities for validating address completeness and geo-location.
"""
import logging
from typing import Dict, Any

logger = logging.getLogger("utils.address_validation")

def validate_address_completeness(address_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Validate that the address has all required fields:
    - address (as street)
    - city
    - state
    - country
    - pincode
    
    Returns a dictionary:
    {
        "address_valid": bool,
        "missing_fields": list
    }
    """
    missing_fields = []
    
    # 1. Street validation: check if 'street' or 'address' is provided and non-empty
    street_val = address_data.get("street") or address_data.get("address")
    if not street_val or not str(street_val).strip():
        missing_fields.append("street")
        
    # 2. Check other fields: city, state, country, pincode
    for field in ["city", "state", "country", "pincode"]:
        val = address_data.get(field)
        if not val or not str(val).strip():
            missing_fields.append(field)
            
    is_valid = len(missing_fields) == 0
    
    logger.info(f"Address completeness validation: valid={is_valid}, missing={missing_fields}")
    
    return {
        "address_valid": is_valid,
        "missing_fields": missing_fields
    }

def validate_geo_location(address_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Stub to support future geo-location coordinate / GPS address validation.
    Currently returns a placeholder success response.
    """
    logger.info("Geo-location validation stub called.")
    return {
        "geo_valid": True,
        "coordinates": {
            "latitude": 19.0760,
            "longitude": 72.8777
        },
        "provider": "MockGeoProvider"
    }
