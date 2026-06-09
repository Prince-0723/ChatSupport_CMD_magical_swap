"""
nodes/structured_json_builder.py — A new independent LangGraph node that outputs structured and validated user JSON.
"""
import logging
import re
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field, field_validator, ValidationError

# Setup logger for this node
logger = logging.getLogger("nodes.structured_json_builder")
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

# ── Pydantic Schemas ──────────────────────────────────────────────────────────

class UserProfileDetailModel(BaseModel):
    """
    Pydantic schema enforcing structure, non-empty fields, and valid email format.
    """
    name: str = Field(..., min_length=1, description="Full name of the user")
    email: str = Field(..., min_length=1, description="Email address of the user")
    address: str = Field(..., min_length=1, description="Street/main address")
    city: str = Field(..., min_length=1, description="City name")
    state: str = Field(..., min_length=1, description="State/Province name")
    country: str = Field(..., min_length=1, description="Country name")

    @field_validator("name", "email", "address", "city", "state", "country", mode="before")
    @classmethod
    def strip_whitespace(cls, v: Any) -> Any:
        if isinstance(v, str):
            return v.strip()
        return v

    @field_validator("email")
    @classmethod
    def validate_email_format(cls, v: str) -> str:
        # Simple robust email regex pattern
        email_regex = r"^[\w\.-]+@[\w\.-]+\.\w+$"
        if not re.match(email_regex, v):
            raise ValueError(f"Invalid email address format: {v}")
        return v

class StructuredJsonOutput(BaseModel):
    """
    Output wrapper matching the requested structure.
    """
    user: UserProfileDetailModel

# ── LangGraph Node ────────────────────────────────────────────────────────────

def structured_json_builder_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    LangGraph node: StructuredJsonBuilder
    
    Responsibilities:
    1. Read 'user_profile', 'validated_address' (or 'address_validation'), and 'collected_user_information' from graph state.
    2. Extract and merge: name, email, address, city, state, country.
    3. Perform validation using Pydantic model UserProfileDetailModel.
    4. Return structured JSON matching schema under the "user" key.
    5. Does not call LLM.
    """
    logger.info("Starting StructuredJsonBuilder node execution.")
    
    # 1. Read input dictionaries
    user_profile = state.get("user_profile") or {}
    validated_address = state.get("validated_address") or state.get("address_validation") or {}
    collected_user_info = state.get("collected_user_information") or {}
    state_user = state.get("user") or {}
    
    if not isinstance(user_profile, dict):
        user_profile = {}
    if not isinstance(validated_address, dict):
        validated_address = {}
    if not isinstance(collected_user_info, dict):
        collected_user_info = {}
    if not isinstance(state_user, dict):
        state_user = {}

    # 2. Extract fields with redundancy and fallback logic
    name = user_profile.get("name") or collected_user_info.get("name") or state_user.get("name")
    email = user_profile.get("email") or collected_user_info.get("email") or state_user.get("email")
    
    address = (
        user_profile.get("address") 
        or validated_address.get("address") 
        or validated_address.get("street") 
        or collected_user_info.get("address") 
        or state_user.get("address")
    )
    
    city = (
        user_profile.get("city") 
        or validated_address.get("city") 
        or collected_user_info.get("city") 
        or state_user.get("city")
    )
    
    state_val = (
        user_profile.get("state") 
        or validated_address.get("state") 
        or collected_user_info.get("state") 
        or state_user.get("state")
    )
    
    country = (
        user_profile.get("country") 
        or validated_address.get("country") 
        or collected_user_info.get("country") 
        or state_user.get("country")
    )

    # 3. Build data dict
    raw_data = {
        "name": name,
        "email": email,
        "address": address,
        "city": city,
        "state": state_val,
        "country": country
    }
    
    # Log the payload before validation
    logger.info(f"StructuredJsonBuilder payload to validate: {raw_data}")

    try:
        # 4. Perform schema validation using Pydantic
        validated_user = UserProfileDetailModel(**raw_data)
        output_model = StructuredJsonOutput(user=validated_user)
        validated_dict = output_model.model_dump()
        
        logger.info(f"StructuredJsonBuilder successfully validated: {validated_dict}")
        return validated_dict
        
    except ValidationError as ve:
        logger.error(f"StructuredJsonBuilder schema validation failed: {ve}")
        # Reraise validation error so that graph execution knows the constraints failed
        raise ve
