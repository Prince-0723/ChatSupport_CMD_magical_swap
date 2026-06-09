"""
user_db/repository/json_repo.py — JSON implementation of UserRepository.
"""
import json
import os
from typing import Optional, List
from user_db.models import User
from user_db.repository.base import UserRepository
from user_db.exceptions import DatabaseConnectionError
from user_db.utils.logger import get_logger

logger = get_logger(__name__)

class JSONUserRepository(UserRepository):
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.users_data = []
        self._load_data()

    def _load_data(self):
        if not os.path.exists(self.file_path):
            logger.error(f"Sample data file not found at: {self.file_path}")
            raise DatabaseConnectionError(f"Data file {self.file_path} does not exist.")
        try:
            with open(self.file_path, "r", encoding="utf-8") as f:
                self.users_data = json.load(f)
            logger.info(f"Loaded {len(self.users_data)} users from JSON file.")
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON file: {e}")
            raise DatabaseConnectionError(f"Malformed JSON data file: {e}")
        except Exception as e:
            logger.error(f"Unexpected error loading JSON file: {e}")
            raise DatabaseConnectionError(f"Failed to load user database: {e}")

    def get_user_by_id(self, user_id: str) -> Optional[User]:
        logger.debug(f"JSONRepo: get_user_by_id for ID '{user_id}'")
        for user_dict in self.users_data:
            if user_dict.get("user_id") == user_id:
                return User.from_dict(user_dict)
        return None

    def get_user_by_email(self, email: str) -> Optional[User]:
        logger.debug(f"JSONRepo: get_user_by_email for Email '{email}'")
        email_lower = email.lower().strip()
        for user_dict in self.users_data:
            if user_dict.get("email", "").lower().strip() == email_lower:
                return User.from_dict(user_dict)
        return None

    def search_user(self, query: str) -> List[User]:
        logger.debug(f"JSONRepo: search_user for query '{query}'")
        query_lower = query.lower().strip()
        results = []
        for user_dict in self.users_data:
            match = (
                query_lower in user_dict.get("name", "").lower() or
                query_lower in user_dict.get("email", "").lower() or
                query_lower in user_dict.get("phone", "").lower() or
                query_lower in user_dict.get("city", "").lower() or
                query_lower in user_dict.get("state", "").lower() or
                query_lower in user_dict.get("country", "").lower()
            )
            if match:
                results.append(User.from_dict(user_dict))
        return results

    def update_user_field(self, user_id: str, field: str, value: str) -> bool:
        logger.info(f"JSONRepo: Updating field '{field}' to '{value}' for user ID '{user_id}'")
        db_field = "address" if field == "street" else field
        
        found = False
        for user_dict in self.users_data:
            if user_dict.get("user_id") == user_id:
                user_dict[db_field] = value
                found = True
                break
                
        if found:
            try:
                with open(self.file_path, "w", encoding="utf-8") as f:
                    json.dump(self.users_data, f, indent=2)
                logger.info("JSONRepo: Saved updated user profile to file.")
                return True
            except Exception as e:
                logger.error(f"JSONRepo: Failed to save updated user profile: {e}")
                raise DatabaseConnectionError(f"Failed to update user profile: {e}")
        return False

