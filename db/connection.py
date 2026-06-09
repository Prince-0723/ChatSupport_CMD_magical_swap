"""
db/connection.py — SQLite connection and schema initialisation.
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(__file__), "..", "chatbot.db")
SCHEMA_PATH = os.path.join(os.path.dirname(__file__), "..", "schema.sql")


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    with get_conn() as conn:
        with open(SCHEMA_PATH, "r") as f:
            conn.executescript(f.read())
