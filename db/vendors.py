"""
db/vendors.py — Vendor and category queries.
"""

from .connection import get_conn


def find_vendors(category: str, location: str) -> list:
    """Find available vendors matching category and location (case-insensitive)."""
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT v.name, c.name AS category, v.description,
                      v.location, v.rating, v.phone
               FROM vendors v
               JOIN categories c ON v.category_id = c.id
               WHERE LOWER(c.name) = LOWER(?)
                 AND LOWER(v.location) = LOWER(?)
                 AND v.available = 1
               ORDER BY v.rating DESC""",
            (category, location)
        ).fetchall()
    return [dict(r) for r in rows]


def get_all_categories() -> list:
    with get_conn() as conn:
        rows = conn.execute("SELECT name FROM categories").fetchall()
    return [r["name"] for r in rows]

def get_all_cities() -> list:
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT DISTINCT location FROM vendors ORDER BY location"
        ).fetchall()
    return [r["location"] for r in rows]
