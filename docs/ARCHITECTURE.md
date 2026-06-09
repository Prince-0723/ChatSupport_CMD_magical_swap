# 🏗️ Seva: Technical Architecture Guide

This document provides a comprehensive technical overview of the architectural patterns, state machine designs, data structures, and database schemas that power the Seva Home Services CLI Chatbot.

---

## ── System Block Diagram ──────────────────────────

The application follows a decoupled multi-tier architecture where the interactive frontend CLI layer communicates with an orchestration engine that coordinates OpenAI API streams and direct SQLite transactions.

```mermaid
graph TD
    User([User Terminal]) <--> Main[main.py: App Entry & Auth]
    Main <--> Engine[nodes/graph.py: LangGraph Engine]
    
    subgraph Orchestration [LangGraph State Machine]
        Engine --> G[greeting_node]
        G --> C[chat_node]
        C -->|Conditional Route| R{_route_after_chat}
        R -->|If Incomplete / Quit| END1[END]
        R -->|If Complete| V[vendor_search_node]
        V --> D[display_results_node]
        D --> END2[END]
    end

    subgraph LLM Layer
        C <--> OpenAI[[OpenAI API: gpt-4o-mini]]
        G <--> OpenAI
    end

    subgraph Data Access Layer [SQLite Database]
        Main <--> AuthDB[(db/auth.py)]
        Main <--> SessDB[(db/sessions.py)]
        C --> MsgDB[(db/messages.py)]
        V --> VendDB[(db/vendors.py)]
        
        AuthDB <--> DB[(chatbot.db)]
        SessDB <--> DB
        MsgDB <--> DB
        VendDB <--> DB
    end

    classDef default fill:#f9f9f9,stroke:#333,stroke-width:1px;
    classDef highlight fill:#e1f5fe,stroke:#03a9f4,stroke-width:2px;
    classDef dbStyle fill:#efebe9,stroke:#795548,stroke-width:1px;
    class Orchestration,LLMLayer highlight;
    class DataAccessLayer dbStyle;
```

---

## ── LangGraph State Machine Architecture ──────────

At the core of Seva is a deterministic state machine orchestrated by **LangGraph**. A shared, stateful dictionary flows through the registered nodes, serving as a unified memory boundary.

### 1. Unified State Context (`ChatState`)
Defined in `nodes/state.py`, this TypedDict governs the entire lifecycle of a single session:

```python
from typing import TypedDict, Optional

class ChatState(TypedDict):
    user: dict              # Dictionary containing logged-in user details (id, name, city, email)
    session_id: int         # Numeric unique key corresponding to the database chat session
    history: list           # Chat message list following the OpenAI message schema format
    extracted: Optional[dict]# Extracted JSON booking parameters (null until collection terminates)
    vendors: Optional[list] # List of vendor rows matching category & location (populated by search node)
    done: bool              # Boolean flag signifying premature exit (e.g. 'quit', 'exit')
```

### 2. State Node Operations
The graph registers four distinct computing units (`nodes/graph.py`):

1.  **`greeting` (`nodes/greeting.py`):**
    *   **Function:** Generates a dynamic starting prompt personalized using metadata from `state["user"]`.
    *   **Integration:** Issues a stream request to OpenAI with the system prompt, saves message logs, increments token tracking tables, and appends the assistant reply to `state["history"]`.
2.  **`chat` (`nodes/chat.py`):**
    *   **Function:** Handles the active, repeating interactive keyboard prompt.
    *   **Logic:** Receives stdin from the terminal and forwards it along with `state["history"]` to the OpenAI endpoint.
    *   **Parsing Block:** Looks for raw Markdown JSON code blocks containing `"collected": true` in the streaming response.
    *   **Date Resolution:** If parameters are found, parses the raw string in `preferred_date` using custom regexes and `dateparser`.
    *   **State Impact:** Overwrites `state["extracted"]` with the normalized data model when complete.
3.  **`vendor_search` (`nodes/vendor_search.py`):**
    *   **Function:** Conducts a database lookup.
    *   **Logic:** Reads `service_category` and `location` variables from `state["extracted"]`, defaults missing locations to `state["user"]["city"]`, and queries matching available vendors.
    *   **State Impact:** Updates `state["vendors"]`.
4.  **`display_results` (`nodes/display_results.py`):**
    *   **Function:** Outputs structured results to the CLI.
    *   **Logic:** Prints out matching vendor details (ordered by rating) as a formatted JSON array, compiles the user's booking ticket summary, and lists final session token usage statistics.

### 3. Conditional Routing Graph
Transitions from the `chat` node are ruled by `_route_after_chat(state)`:

```mermaid
graph TD
    Chat[chat_node completes] --> Eval{Inspect state}
    Eval -->|state['done'] is True| End[END]
    Eval -->|state['extracted'] is None| Loop[Return to chat input loop]
    Eval -->|state['extracted'] has data| Search[Route to vendor_search]
```

---

## ── Relational SQLite Schema & ER Diagram ──────────

Seva utilizes SQLite for relational persistence. The system models complex interactions between accounts, categories, registered vendors, chat sessions, message structures, and real-time token tracking.

### 1. Database Entity-Relationship Diagram

```mermaid
erDiagram
    users ||--o{ chat_sessions : "starts"
    categories ||--o{ vendors : "classifies"
    chat_sessions ||--o{ messages : "contains"
    chat_sessions ||--o{ token_usage : "tracks"

    users {
        INTEGER id PK "AUTOINCREMENT"
        TEXT username UK "NOT NULL"
        TEXT password "NOT NULL"
        TEXT name "NOT NULL"
        TEXT email "NOT NULL"
        TEXT city
        TEXT created_at "DEFAULT CURRENT_TIMESTAMP"
    }

    categories {
        INTEGER id PK "AUTOINCREMENT"
        TEXT name UK "NOT NULL"
    }

    vendors {
        INTEGER id PK "AUTOINCREMENT"
        TEXT name "NOT NULL"
        INTEGER category_id FK "REFERENCES categories(id)"
        TEXT description
        TEXT location "NOT NULL"
        REAL rating "DEFAULT 4.0"
        TEXT phone
        INTEGER available "DEFAULT 1 (Boolean)"
    }

    chat_sessions {
        INTEGER id PK "AUTOINCREMENT"
        INTEGER user_id FK "REFERENCES users(id)"
        TEXT started_at "DEFAULT CURRENT_TIMESTAMP"
        TEXT ended_at
    }

    messages {
        INTEGER id PK "AUTOINCREMENT"
        INTEGER session_id FK "REFERENCES chat_sessions(id)"
        TEXT role "NOT NULL"
        TEXT content "NOT NULL"
        INTEGER tokens "DEFAULT 0"
        TEXT created_at "DEFAULT CURRENT_TIMESTAMP"
    }

    token_usage {
        INTEGER id PK "AUTOINCREMENT"
        INTEGER session_id FK "REFERENCES chat_sessions(id)"
        INTEGER input_tokens "DEFAULT 0"
        INTEGER output_tokens "DEFAULT 0"
        INTEGER total_tokens "DEFAULT 0"
        TEXT logged_at "DEFAULT CURRENT_TIMESTAMP"
    }
```

### 2. Table-by-Table Technical Specifications

#### `users`
Persists registered accounts. User profile parameters (like `city`) serve as key parameters in downstream booking lookups.
*   `id`: Primary Key (Integer Autoincrement)
*   `username`: Unique, indexable handle (Text, Not Null)
*   `password`: Plaintext password verification key for CLI login (Text, Not Null)
*   `name`: Display name utilized in LLM system personalization (Text, Not Null)
*   `city`: Default location fallback string (Text, Nullable)
*   `created_at`: Row creation timestamp (Text, Default Current Time)

#### `categories`
Maintains valid categories for home services.
*   `id`: Primary Key (Integer Autoincrement)
*   `name`: Category trade type, restricted to: `plumbing`, `electrician`, `cleaning`, `carpentry`, `painting` (Text, Unique, Not Null)

#### `vendors`
Contains available service providers. Contains a multi-column uniqueness constraint to prevent seed replication.
*   `id`: Primary Key (Integer Autoincrement)
*   `name`: Professional service agency name (Text, Not Null)
*   `category_id`: Foreign Key pointing to `categories(id)` (Integer, Not Null)
*   `description`: Descriptive overview of skills or specialty (Text, Nullable)
*   `location`: Operational coverage city (Text, Not Null)
*   `rating`: Numerical score for ranking results, between 1.0 and 5.0 (Real, Default 4.0)
*   `phone`: Numerical contact string (Text, Nullable)
*   `available`: Active status flag mapped as integer booleans (Integer, 1 = Active / 0 = Inactive)

#### `chat_sessions`
Represents an active interactive session instance linked to an authenticated user ID.
*   `id`: Primary Key (Integer Autoincrement)
*   `user_id`: Foreign Key referencing `users(id)` (Integer, Not Null)
*   `started_at`: Login trigger timestamp (Text, Default Current Time)
*   `ended_at`: Logout termination timestamp (Text, Nullable)

#### `messages`
Maintains conversational exchanges recorded within active chat windows. Used for history compilation and token accountability.
*   `id`: Primary Key (Integer Autoincrement)
*   `session_id`: Foreign Key referencing `chat_sessions(id)` (Integer, Not Null, Cascade Delete)
*   `role`: Identity identifier (`user` or `assistant`) (Text, Not Null)
*   `content`: Raw text body exchanged during interaction (Text, Not Null)
*   `tokens`: Approximate count of word/token sizes (Integer, Default 0)

#### `token_usage`
Real-time diagnostic table monitoring OpenAI API model usage.
*   `id`: Primary Key (Integer Autoincrement)
*   `session_id`: Foreign Key referencing `chat_sessions(id)` (Integer, Not Null, Cascade Delete)
*   `input_tokens`: Consumed input parameters (Integer, Default 0)
*   `output_tokens`: Produced response parameters (Integer, Default 0)
*   `total_tokens`: Composite token summation (Integer, Default 0)

---

## ── Code Component & Module Classification ───────

To maximize testability and follow clean code standards, the application divides operations into distinct modular namespaces:

### 1. Orchestration Engine (`/nodes`)
Coordinating state changes and UI interaction.
*   **`graph.py`:** Configures node endpoints, hooks conditional functions, and wraps compile results in a clean `GraphRunner` class to isolate LangGraph setup from `main.py`.
*   **`chat.py`:** Embeds natural language date resolvers (`resolve_date`) alongside the API streaming block, creating a robust loop that collects data without printing raw JSON templates.

### 2. Prompt Assets (`/prompts`)
*   **`seva_prompt.py`:** Contains the system prompt instructions. Governs behavioral parameters including Hindi/Hinglish detection, out-of-scope filtering guidelines, and explicit JSON output templates.

### 3. Data Access Layer (`/db`)
*   **`connection.py`:** Leverages context managers for database transactions and enforces foreign key constraints at connection startup: `PRAGMA foreign_keys = ON`.
*   **`sessions.py`:** Coordinates post-conversation data disposal (`delete_session_data`) to prevent conversational history leakage on shared terminal environments.

### 4. Visual Utilities (`/utils`)
*   **`terminal.py`:** Provides ANSI color code configurations to keep terminal output readable and organized.
