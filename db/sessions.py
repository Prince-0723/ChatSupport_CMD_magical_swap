"""
db/sessions.py — Chat session and token summary queries.
"""

from .connection import get_conn


def create_session(user_id: int) -> int:
    with get_conn() as conn:
        cur = conn.execute(
            "INSERT INTO chat_sessions (user_id) VALUES (?)", (user_id,)
        )
        return cur.lastrowid


def close_session(session_id: int):
    with get_conn() as conn:
        conn.execute(
            "UPDATE chat_sessions SET ended_at = datetime('now') WHERE id = ?",
            (session_id,)
        )


def get_token_summary(session_id: int) -> dict:
    with get_conn() as conn:
        row = conn.execute(
            """SELECT SUM(input_tokens) as inp, SUM(output_tokens) as out,
                      SUM(total_tokens) as total
               FROM token_usage WHERE session_id = ?""",
            (session_id,)
        ).fetchone()
    return dict(row) if row else {"inp": 0, "out": 0, "total": 0}


def delete_session_data(session_id: int):
    """
    Session khatam hone par saara chat data delete karo.
    Sirf users table safe rahegi — baaki sab clean ho jaayega.
    """
    with get_conn() as conn:
        # pehle token_usage delete karo (FK dependency)
        conn.execute(
            "DELETE FROM token_usage WHERE session_id = ?",
            (session_id,)
        )
        # phir messages delete karo (FK dependency)
        conn.execute(
            "DELETE FROM messages WHERE session_id = ?",
            (session_id,)
        )
        # aakhir mein session record delete karo
        conn.execute(
            "DELETE FROM chat_sessions WHERE id = ?",
            (session_id,)
        )