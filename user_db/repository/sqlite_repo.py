"""
user_db/repository/sqlite_repo.py — SQLite implementation of UserRepository.
"""
import sqlite3
import os
import json
from typing import Optional, List
from user_db.models import User
from user_db.repository.base import UserRepository
from user_db.exceptions import DatabaseConnectionError
from user_db.utils.logger import get_logger

logger = get_logger(__name__)

class SQLiteUserRepository(UserRepository):
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()

    def _get_conn(self) -> sqlite3.Connection:
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            return conn
        except Exception as e:
            logger.error(f"Failed to connect to SQLite database at {self.db_path}: {e}")
            raise DatabaseConnectionError(f"Database connection failed: {e}")

    def _init_db(self):
        try:
            # Ensure containing directory exists
            db_dir = os.path.dirname(self.db_path)
            if db_dir:
                os.makedirs(db_dir, exist_ok=True)
                
            with self._get_conn() as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS dummy_users (
                        user_id TEXT PRIMARY KEY,
                        name TEXT NOT NULL,
                        email TEXT NOT NULL UNIQUE,
                        phone TEXT NOT NULL,
                        address TEXT NOT NULL,
                        city TEXT NOT NULL,
                        state TEXT NOT NULL,
                        country TEXT NOT NULL,
                        pincode TEXT NOT NULL,
                        pan TEXT NOT NULL,
                        created_at TEXT NOT NULL
                    )
                """)
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM dummy_users")
                count = cursor.fetchone()[0]
                if count == 0:
                    logger.info("Initializing and seeding SQLite database with sample users.")
                    # Seed from sample_users.json
                    json_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "sample_users.json")
                    if os.path.exists(json_path):
                        with open(json_path, "r", encoding="utf-8") as f:
                            users = json.load(f)
                            for user in users:
                                conn.execute("""
                                    INSERT INTO dummy_users (user_id, name, email, phone, address, city, state, country, pincode, pan, created_at)
                                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                """, (
                                    user["user_id"], user["name"], user["email"], user["phone"],
                                    user["address"], user["city"], user["state"], user["country"],
                                    user["pincode"], user["pan"], user["created_at"]
                                ))
                        logger.info(f"Successfully seeded {len(users)} users to SQLite database.")
                    else:
                        logger.warning(f"Seeding skipped. JSON file not found at: {json_path}")
        except Exception as e:
            logger.error(f"Error initializing SQLite database: {e}")
            raise DatabaseConnectionError(f"Failed to initialize database: {e}")

    def get_user_by_id(self, user_id: str) -> Optional[User]:
        logger.debug(f"SQLiteRepo: get_user_by_id for ID '{user_id}'")
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM dummy_users WHERE user_id = ?", (user_id,))
                row = cursor.fetchone()
                if row:
                    return User.from_dict(dict(row))
                return None
        except Exception as e:
            logger.error(f"SQLite error in get_user_by_id: {e}")
            raise DatabaseConnectionError(f"Database query failed: {e}")

    def get_user_by_email(self, email: str) -> Optional[User]:
        logger.debug(f"SQLiteRepo: get_user_by_email for Email '{email}'")
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT * FROM dummy_users WHERE LOWER(email) = LOWER(?)", (email.strip(),))
                row = cursor.fetchone()
                if row:
                    return User.from_dict(dict(row))
                return None
        except Exception as e:
            logger.error(f"SQLite error in get_user_by_email: {e}")
            raise DatabaseConnectionError(f"Database query failed: {e}")

    def search_user(self, query: str) -> List[User]:
        logger.debug(f"SQLiteRepo: search_user for query '{query}'")
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                like_query = f"%{query.strip()}%"
                cursor.execute("""
                    SELECT * FROM dummy_users
                    WHERE name LIKE ? OR email LIKE ? OR phone LIKE ? OR city LIKE ? OR state LIKE ? OR country LIKE ?
                """, (like_query, like_query, like_query, like_query, like_query, like_query))
                rows = cursor.fetchall()
                return [User.from_dict(dict(row)) for row in rows]
        except Exception as e:
            logger.error(f"SQLite error in search_user: {e}")
            raise DatabaseConnectionError(f"Database query failed: {e}")

    def update_user_field(self, user_id: str, field: str, value: str) -> bool:
        logger.info(f"SQLiteRepo: Updating field '{field}' to '{value}' for user ID '{user_id}'")
        db_field = "address" if field == "street" else field
        
        allowed_columns = ["name", "email", "phone", "address", "city", "state", "country", "pincode", "pan", "created_at"]
        if db_field not in allowed_columns:
            logger.error(f"SQLiteRepo: Field '{db_field}' is not allowed for update.")
            return False
            
        try:
            with self._get_conn() as conn:
                cursor = conn.cursor()
                cursor.execute(f"UPDATE dummy_users SET {db_field} = ? WHERE user_id = ?", (value, user_id))
                return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"SQLiteRepo error in update_user_field: {e}")
            raise DatabaseConnectionError(f"Database update failed: {e}")

