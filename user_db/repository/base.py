"""
user_db/repository/base.py — Abstract UserRepository base class definition.
"""
from abc import ABC, abstractmethod
from typing import Optional, List
from user_db.models import User

class UserRepository(ABC):
    @abstractmethod
    def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Retrieve user by user_id. Returns None if not found."""
        pass

    @abstractmethod
    def get_user_by_email(self, email: str) -> Optional[User]:
        """Retrieve user by email address. Returns None if not found."""
        pass

    @abstractmethod
    def search_user(self, query: str) -> List[User]:
        """Search users matching query (name, email, phone, city, state, country). Returns list of matching Users."""
        pass

    @abstractmethod
    def update_user_field(self, user_id: str, field: str, value: str) -> bool:
        """Update a specific field for a user in the database."""
        pass

