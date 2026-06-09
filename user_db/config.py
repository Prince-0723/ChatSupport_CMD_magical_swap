"""
user_db/config.py — Configuration settings for the Dummy User Database.
"""
import os

# Root directory of this module
MODULE_DIR = os.path.dirname(os.path.abspath(__file__))

# Data store configuration (can be 'json' or 'sqlite')
DB_TYPE = os.environ.get("DUMMY_DB_TYPE", "json").lower()

# Paths to data storage
JSON_DATA_PATH = os.environ.get(
    "DUMMY_JSON_PATH",
    os.path.join(MODULE_DIR, "data", "sample_users.json")
)
SQLITE_DB_PATH = os.environ.get(
    "DUMMY_SQLITE_PATH",
    os.path.join(MODULE_DIR, "data", "dummy_user.db")
)

# Logging Configuration
LOG_LEVEL = os.environ.get("DUMMY_DB_LOG_LEVEL", "INFO").upper()
