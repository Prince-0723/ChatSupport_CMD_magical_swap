"""
main.py — Entry point for the AI Service Chatbot
Run: python main.py
"""

import sys
from dotenv import load_dotenv
load_dotenv()

from db.connection import init_db
from db.auth import authenticate_user
from db.sessions import create_session, close_session, delete_session_data
from db.vendors import get_all_categories, get_all_cities
from utils.terminal import C, banner, hr
from nodes.graph import build_graph


# ── Auth ──────────────────────────────────────────────────────────────────────

def login() -> dict:
    from user_db import get_user_service
    service = get_user_service()
    
    try:
        users = service.repository.search_user("")
    except Exception as e:
        print(f"{C.RED}Error loading user database: {e}{C.RESET}")
        sys.exit(1)
        
    if not users:
        print(f"{C.RED}No users found in database.{C.RESET}")
        sys.exit(1)
        
    print(f"\n{C.BOLD}Available Users:{C.RESET}")
    for idx, u in enumerate(users, start=1):
        print(f"  {idx}. {u.name} ({u.user_id})")
        
    print(f"\nType a number (1-{len(users)}), User ID (e.g. USR001), or Name to select.\n")
    
    selected_user = None
    for attempt in range(3):
        choice = input("Select User ID / Name / Number: ").strip()
        if not choice:
            continue
            
        # 1. Match by index number
        if choice.isdigit():
            val = int(choice)
            if 1 <= val <= len(users):
                selected_user = users[val - 1]
                break
                
        # 2. Match by user_id
        for u in users:
            if u.user_id.lower() == choice.lower():
                selected_user = u
                break
        if selected_user:
            break
            
        # 3. Match by name
        for u in users:
            if choice.lower() in u.name.lower():
                selected_user = u
                break
        if selected_user:
            break
            
        print(f"{C.RED}✗ User '{choice}' not found. Please try again.{C.RESET}\n")
        
    if not selected_user:
        print(f"{C.RED}Too many failed login attempts. Exiting.{C.RESET}")
        sys.exit(1)
        
    print(f"\n{C.GREEN}✓ Welcome back, {selected_user.name}!{C.RESET}")
    
    profile = selected_user.to_dict()
    
    # Sync SQLite record
    from db.connection import get_conn
    sqlite_id = None
    with get_conn() as conn:
        row = conn.execute(
            "SELECT id FROM users WHERE username = ?",
            (profile["user_id"],)
        ).fetchone()
        if row:
            sqlite_id = row[0]
        else:
            cursor = conn.execute(
                "INSERT INTO users (username, password, name, email, city) VALUES (?, ?, ?, ?, ?)",
                (profile["user_id"], profile["user_id"], profile["name"], profile["email"], profile["city"])
            )
            sqlite_id = cursor.lastrowid
            
    user = {
        "id": sqlite_id,
        "user_id": profile["user_id"],
        "username": profile["user_id"],
        "name": profile["name"],
        "email": profile["email"],
        "city": profile["city"],
        "state": profile["state"],
        "country": profile["country"],
        "pincode": profile["pincode"],
        "address": profile["address"],
        "phone": profile["phone"],
        "pan": profile["pan"]
    }
    return user


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    import os
    if not os.environ.get("OPENAI_API_KEY", ""):
        print(f"\n{C.RED}╔══════════════════════════════════════════════╗")
        print(f"║  OPENAI_API_KEY not set!                     ║")
        print(f"║                                              ║")
        print(f"║  Get your key:                               ║")
        print(f"║  https://platform.openai.com/api-keys        ║")
        print(f"║                                              ║")
        print(f"║  Then add to .env file:                      ║")
        print(f"║  OPENAI_API_KEY=sk-...                       ║")
        print(f"╚══════════════════════════════════════════════╝{C.RESET}\n")
        sys.exit(1)

    init_db()
    banner()

    # Step 1: Login
    user = login()

    # Step 2: Create session
    session_id = create_session(user["id"])

    # Step 2.5: Run Profile Collector Graph to validate and complete user profile details
    from nodes.profile_collector_graph import build_profile_collector_graph
    collector_graph = build_profile_collector_graph()
    config = {"configurable": {"thread_id": f"profile-{user['username']}"}}
    
    initial_state = {
        "user": user,
        "session_id": session_id,
        "history": [],
        "extracted": None,
        "vendors": None,
        "done": False,
        
        "user_id": user["user_id"],
        "user_profile": None,
        "profile_found": False,
        "address_valid": None,
        "address_validation": None,
        "missing_information": None,
        "missing_fields": [],
        "requires_user_input": None,
        "questions": [],
        "user_input": None
    }
    
    state = collector_graph.invoke(initial_state, config)
    
    while state.get("requires_user_input") is True:
        questions = state.get("questions", [])
        if questions:
            print(f"\n{C.YELLOW}Profile verification needed:{C.RESET}")
            print(f"  {questions[0]}")
            try:
                user_typed_input = input(f"{C.BOLD}You:{C.RESET} ").strip()
            except (KeyboardInterrupt, EOFError):
                print(f"\n{C.DIM}Exiting.{C.RESET}")
                sys.exit(0)
                
            if user_typed_input.lower() in ("quit", "exit", "bye"):
                print(f"\n{C.DIM}Exiting.{C.RESET}")
                sys.exit(0)
                
            collector_graph.update_state(config, {"user_input": user_typed_input})
            state = collector_graph.invoke(None, config)
        else:
            break
            
    # Update local user info with validated profile details
    user_profile = state.get("user_profile")
    if user_profile:
        user["city"] = user_profile.get("city") or user.get("city")
        user["email"] = user_profile.get("email") or user.get("email")
        user["name"] = user_profile.get("name") or user.get("name")
        user["address"] = user_profile.get("address")
        user["pincode"] = user_profile.get("pincode")
        user["state"] = user_profile.get("state")
        user["country"] = user_profile.get("country")
        user["phone"] = user_profile.get("phone")
        user["pan"] = user_profile.get("pan")

    # Sync back to chatbot.db SQLite users table
    from db.connection import get_conn
    with get_conn() as conn:
        conn.execute(
            "UPDATE users SET city = ?, email = ? WHERE username = ?",
            (user["city"], user["email"], user["username"])
        )

    # Step 3: Info
    categories = get_all_categories()
    cities     = get_all_cities()
    hr()
    print(f"\n{C.DIM}Available categories: {', '.join(categories)}{C.RESET}")
    print(f"{C.DIM}Your city on file:    {user['city']}{C.RESET}")
    print(f"{C.DIM}Available cities:     {', '.join(cities)}{C.RESET}\n")
    print("Type 'quit' anytime to exit.\n")

    # Step 4: Run LangGraph
    graph = build_graph()
    try:
        graph.run(user=user, session_id=session_id)
    finally:
        # Step 5: Session band karo
        close_session(session_id)

        # Step 6: Saara chat data delete karo — sirf user account bacha rahega
        delete_session_data(session_id)
        print(f"{C.DIM}Session data cleared.{C.RESET}\n")


if __name__ == "__main__":
    main()