"""
user_db/models.py — User model for the Dummy User Database.
"""
from dataclasses import dataclass, asdict
from typing import Dict, Any

@dataclass
class User:
    user_id: str
    name: str
    email: str
    phone: str
    address: str
    city: str
    state: str
    country: str
    pincode: str
    pan: str
    created_at: str

    def to_dict(self) -> Dict[str, Any]:
        """Convert the User instance to a dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "User":
        """Create a User instance from a dictionary."""
        return cls(
            user_id=data.get("user_id", ""),
            name=data.get("name", ""),
            email=data.get("email", ""),
            phone=data.get("phone", ""),
            address=data.get("address", ""),
            city=data.get("city", ""),
            state=data.get("state", ""),
            country=data.get("country", ""),
            pincode=data.get("pincode", ""),
            pan=data.get("pan", ""),
            created_at=data.get("created_at", "")
        )
