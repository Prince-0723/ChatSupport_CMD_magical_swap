"""
nodes/display_results.py — Prints vendors and token summary to the terminal.
"""

from db.sessions import get_token_summary
from utils.terminal import C, hr
from .state import ChatState
import json


def display_results_node(state: ChatState) -> ChatState:
    """Node 4: Display vendor results, booking summary, and token usage."""
    extracted  = state.get("extracted") or {}
    vendors    = state.get("vendors")   or []
    user       = state["user"]
    session_id = state["session_id"]

    cat = extracted.get("service_category", "")
    loc = extracted.get("location", user["city"])

    # ── Vendors ──────────────────────────────────────────────
    hr()
    if not vendors:
        print(f"\n{C.YELLOW}No vendors found for '{cat}' in '{loc}'.{C.RESET}")
        print("Try a different city or category.\n")
    else:
        print(f"\n{C.BOLD}{C.GREEN}✓ Found {len(vendors)} vendor(s) for '{cat}' in '{loc}':{C.RESET}\n")
        # for i, v in enumerate(vendors, 1):
        #     stars = "★" * round(v["rating"]) + "☆" * (5 - round(v["rating"]))
        #     print(f"  {C.BOLD}{i}. {v['name']}{C.RESET}")
        #     print(f"     {C.DIM}{v['description']}{C.RESET}")
        #     print(f"     {v['location']}  |  {C.YELLOW}{stars}{C.RESET} {v['rating']}  |  {v['phone']}")
        #     print()

        print(json.dumps(vendors, indent=2))

    # ── Booking summary ───────────────────────────────────────
    hr()
    print(f"\n{C.BOLD}Booking Summary:{C.RESET}")

    if extracted.get("description"):
        print(f"  {C.DIM}Request  : {extracted['description']}{C.RESET}")

    if extracted.get("priority"):
        priority = extracted["priority"].upper()
        if priority == "HIGH":
            color = C.RED
        elif priority == "MEDIUM":
            color = C.YELLOW
        else:
            color = C.GREEN
        print(f"  {C.DIM}Priority : {color}{priority}{C.RESET}")

    if extracted.get("preferred_date"):
        print(f"  {C.DIM}Date     : {extracted['preferred_date']}{C.RESET}")

    if extracted.get("preferred_time"):
        print(f"  {C.DIM}Time     : {extracted['preferred_time']}{C.RESET}")

    print()

    # ── Token summary ─────────────────────────────────────────
    summary = get_token_summary(session_id)
    hr()
    print(f"\n{C.DIM}Token usage this session:")
    print(f"   Input: {summary['inp']}  |  Output: {summary['out']}  |  Total: {summary['total']}{C.RESET}\n")

    return state