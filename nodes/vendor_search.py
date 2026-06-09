"""
nodes/vendor_search.py — Queries the DB and stores results in state.
"""

from db.vendors import find_vendors
from utils.terminal import C
from .state import ChatState


def vendor_search_node(state: ChatState) -> ChatState:
    """Node 3: Find vendors from the DB based on extracted booking data."""
    extracted = state.get("extracted") or {}
    user = state["user"]

    cat = extracted.get("service_category", "").lower()
    loc = extracted.get("location", user["city"])

    print(f"\n{C.DIM}SQL: WHERE category='{cat}' AND location='{loc}'{C.RESET}")

    vendors = find_vendors(cat, loc)
    return {**state, "vendors": vendors}
