"""
db/messages.py — Message and token logging queries.
"""

from .connection import get_conn


def save_message(session_id: int, role: str, content: str, tokens: int = 0):
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO messages (session_id, role, content, tokens) VALUES (?,?,?,?)",
            (session_id, role, content, tokens)
        )


def get_session_messages(session_id: int) -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT role, content FROM messages WHERE session_id = ? ORDER BY id",
            (session_id,)
        ).fetchall()
    return [dict(r) for r in rows]


def log_tokens(session_id: int, input_t: int, output_t: int):
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO token_usage (session_id, input_tokens, output_tokens, total_tokens)
               VALUES (?, ?, ?, ?)""",
            (session_id, input_t, output_t, input_t + output_t)
        )
