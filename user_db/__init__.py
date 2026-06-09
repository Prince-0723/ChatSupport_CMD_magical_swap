"""
user_db/__init__.py — Package initialization and factories for the Dummy User Database.
"""
import os
from user_db.models import User
from user_db.config import DB_TYPE, JSON_DATA_PATH, SQLITE_DB_PATH
from user_db.repository.base import UserRepository
from user_db.repository.json_repo import JSONUserRepository
from user_db.repository.sqlite_repo import SQLiteUserRepository
from user_db.service.user_service import UserService

from typing import Optional


def get_user_repository(db_type: Optional[str] = None) -> UserRepository:
    """
    Factory function to instantiate the configured UserRepository implementation.
    """
    if db_type is None:
        db_type = os.environ.get("DUMMY_DB_TYPE", "json").lower()

    if db_type == "sqlite":
        db_path = os.environ.get("DUMMY_SQLITE_PATH", SQLITE_DB_PATH)
        return SQLiteUserRepository(db_path)
    else:
        json_path = os.environ.get("DUMMY_JSON_PATH", JSON_DATA_PATH)
        return JSONUserRepository(json_path)

def get_user_service(db_type: Optional[str] = None) -> UserService:
    """
    Factory function to instantiate the UserService with the configured UserRepository.
    """
    repo = get_user_repository(db_type)
    return UserService(repo)

