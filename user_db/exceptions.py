"""
user_db/exceptions.py — Custom exceptions for the Dummy User Database.
"""

class UserDBException(Exception):
    """Base exception for all user database operations."""
    pass

class UserNotFoundError(UserDBException):
    """Raised when a user is not found in the database."""
    pass

class DatabaseConnectionError(UserDBException):
    """Raised when there is an issue connecting or querying the database."""
    pass
