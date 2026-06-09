"""
user_db/service/user_service.py — Service layer class for the Dummy User Database.
"""
from typing import Dict, Any, Optional
from user_db.repository.base import UserRepository
from user_db.exceptions import UserDBException
from user_db.utils.logger import get_logger

logger = get_logger(__name__)

class UserService:
    def __init__(self, repository: UserRepository):
        self.repository = repository

    def fetch_user_profile(self, user_id: str) -> Dict[str, Any]:
        """
        Fetch user profile by user_id.
        Returns a structured success/failure response dictionary.
        """
        try:
            logger.info(f"UserService: Fetching profile for user ID '{user_id}'")
            user = self.repository.get_user_by_id(user_id)
            if not user:
                logger.warning(f"UserService: User with ID '{user_id}' not found.")
                return {
                    "success": False,
                    "message": "User not found"
                }
            logger.info(f"UserService: Successfully retrieved profile for user ID '{user_id}'")
            return {
                "success": True,
                "data": user.to_dict()
            }
        except UserDBException as e:
            logger.error(f"UserService error in fetch_user_profile for ID '{user_id}': {e}")
            return {
                "success": False,
                "message": f"Database error: {str(e)}"
            }
        except Exception as e:
            logger.error(f"Unexpected service error in fetch_user_profile for ID '{user_id}': {e}")
            return {
                "success": False,
                "message": f"An unexpected error occurred: {str(e)}"
            }

    def validate_user_exists(self, user_id: Optional[str] = None, email: Optional[str] = None) -> Dict[str, Any]:
        """
        Validate if a user exists by user_id or email.
        Returns a structured success/failure response dictionary.
        """
        try:
            if not user_id and not email:
                logger.warning("UserService: validate_user_exists called with no identifier.")
                return {
                    "success": False,
                    "message": "Either user_id or email must be provided"
                }

            user = None
            if user_id:
                logger.info(f"UserService: Validating user by ID '{user_id}'")
                user = self.repository.get_user_by_id(user_id)
            elif email:
                logger.info(f"UserService: Validating user by email '{email}'")
                user = self.repository.get_user_by_email(email)

            if not user:
                identifier = user_id if user_id else email
                logger.warning(f"UserService: User '{identifier}' not found.")
                return {
                    "success": False,
                    "message": "User not found"
                }

            logger.info(f"UserService: User exists (user_id='{user.user_id}', email='{user.email}').")
            return {
                "success": True,
                "data": {
                    "exists": True,
                    "user_id": user.user_id,
                    "email": user.email
                }
            }
        except UserDBException as e:
            logger.error(f"UserService error in validate_user_exists: {e}")
            return {
                "success": False,
                "message": f"Database error: {str(e)}"
            }
        except Exception as e:
            logger.error(f"Unexpected service error in validate_user_exists: {e}")
            return {
                "success": False,
                "message": f"An unexpected error occurred: {str(e)}"
            }

    def update_user_profile(self, user_id: str, field: str, value: str) -> Dict[str, Any]:
        """
        Update user profile field in the database.
        Returns a structured success/failure response.
        """
        try:
            logger.info(f"UserService: Updating user '{user_id}' field '{field}' to '{value}'")
            success = self.repository.update_user_field(user_id, field, value)
            if not success:
                logger.warning(f"UserService: Failed to update user '{user_id}' field '{field}' - user not found.")
                return {
                    "success": False,
                    "message": "User not found"
                }
            return {
                "success": True,
                "data": {"user_id": user_id, "updated_field": field}
            }
        except UserDBException as e:
            logger.error(f"UserService error in update_user_profile: {e}")
            return {
                "success": False,
                "message": f"Database error: {str(e)}"
            }
        except Exception as e:
            logger.error(f"Unexpected service error in update_user_profile: {e}")
            return {
                "success": False,
                "message": f"An unexpected error occurred: {str(e)}"
            }

