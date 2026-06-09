# AI Service Chatbot (Seva)

A CLI chatbot for home services booking, powered by OpenAI and orchestrated with **LangGraph**.

---

## 📖 Project Documentation

To understand the architecture, application flow, and low-level code implementation details of this project, refer to the detailed guides below:

*   **[Technical Implementation Details](file:///c:/Users/Administrator/OneDrive/Desktop/ai_chatbot_service_agent/ChatSupport_CMD/docs/IMPLEMENTATION.md)**: A low-level deep dive into the code modules, date resolver regex parsing, streaming JSON terminal suppression, database schemas, and the privacy cascading cleanup lifecycle.
*   **[Application Runtime & Conversation Flow](file:///c:/Users/Administrator/OneDrive/Desktop/ai_chatbot_service_agent/ChatSupport_CMD/docs/APP_FLOW.md)**: Explains the boot sequence, active graph nodes loop, reasoning gate checks, validation boundaries, and teardown process.
*   **[Technical Architecture Guide](file:///c:/Users/Administrator/OneDrive/Desktop/ai_chatbot_service_agent/ChatSupport_CMD/docs/ARCHITECTURE.md)**: Details the Decoupled Multi-Tier System Diagram, the LangGraph `ChatState` memory structure, and the Relational SQLite Entity-Relationship Diagram.
*   **[Technical Implementation Plan & Retrospective](file:///c:/Users/Administrator/OneDrive/Desktop/ai_chatbot_service_agent/ChatSupport_CMD/docs/IMPLEMENTATION_PLAN.md)**: Checklist of completed milestones and blueprints for future expansion features (e.g., booking scheduler, distance calculations, rating loops).

---


## Folder Structure

```
ai_cmd/
├── main.py               ← Entry point (run this)
├── schema.sql            ← SQLite schema + seed data
├── chatbot.db            ← SQLite database (auto-created)
├── .env                  ← API key (copy from .env.example)
├── requirements.txt
│
├── prompts/
│   ├── __init__.py
│   └── seva_prompt.py    ← System prompt for the Seva assistant
│
├── nodes/
│   ├── __init__.py
│   ├── state.py          ← LangGraph ChatState (TypedDict)
│   ├── graph.py          ← Graph builder + conditional routing
│   ├── greeting.py       ← Node 1: opening greeting
│   ├── chat.py           ← Node 2: interactive chat loop
│   ├── vendor_search.py  ← Node 3: SQL vendor lookup
│   └── display_results.py← Node 4: print results + token summary
│
├── db/
│   ├── __init__.py
│   ├── connection.py     ← get_conn(), init_db()
│   ├── auth.py           ← authenticate_user()
│   ├── sessions.py       ← create/close session, token summary
│   ├── messages.py       ← save_message(), log_tokens()
│   └── vendors.py        ← find_vendors(), get_all_categories()
│
└── utils/
    ├── __init__.py
    └── terminal.py       ← Colours (C), banner(), hr()
```

## LangGraph Flow

```
[greeting] → [chat] ──collected?──→ [vendor_search] → [display_results] → END
                    └── quit/done ──────────────────────────────────────→ END
```

## Setup

```bash
pip install -r requirements.txt

cp .env.example .env
# Edit .env and add your OpenAI API key

python main.py
```

Demo accounts: `rahul / rahul123` · `priya / priya123`


Flow Chart :- 
graph.run()
    ↓
[greeting] — AI welcome message
    ↓
[chat] ←─────────────────────────┐
    ↓                            │
  Get user input                 │
    ↓                            │
  Call AI API                    │
    ↓                            │
  Is JSON returned?              │
  ├── NO (fields missing) ───────┘  ← loop again
  └── YES (collected:true)
    ↓
_route_after_chat()
  ├── done=True / extracted=None → END (nothing happened)
  └── extracted is set
        ↓
    [vendor_search] — DB query
        ↓
    [display_results] — print final output
        ↓
       END