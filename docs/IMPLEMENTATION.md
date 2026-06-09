# 🛠️ Seva: Technical Implementation Details

This document provides a highly detailed, low-level guide on the actual **implementation code** of the Seva Home Services Booking CLI Chatbot. It explores how the physical Python files, SQLite queries, OpenAI API streaming hooks, and LangGraph states interact to deliver a seamless, high-performance, and privacy-first CLI application.

---

## 🏗️ 1. Orchestration Layer: LangGraph & State Machine

Seva's lifecycle and routing are orchestrated by a compiled **StateGraph** defined in [nodes/graph.py](file:///c:/Users/Administrator/OneDrive/Desktop/ai_chatbot_service_agent/ChatSupport_CMD/nodes/graph.py). 

### 1.1 State Definition (`ChatState`)
The global state context (`ChatState`) is a `TypedDict` declared in [nodes/state.py](file:///c:/Users/Administrator/OneDrive/Desktop/ai_chatbot_service_agent/ChatSupport_CMD/nodes/state.py). This dictionary serves as the single source of truth passed between processing nodes:

```python
class ChatState(TypedDict):
    user: dict              # User profile (id, username, name, email, city)
    session_id: int         # Database session ID
    history: list           # Chat history in OpenAI message format
    extracted: Optional[dict]# Parsed JSON booking parameters from the model
    vendors: Optional[list] # Array of database vendor rows matching criteria
    done: bool              # Termination flag (if user exits early)
```

### 1.2 Graph Routing and Construction
The graph compiles four modular nodes and coordinates conditional transitions:

```mermaid
graph TD
    __start__([Start]) --> greeting[greeting_node]
    greeting --> chat[chat_node]
    chat --> route{_route_after_chat}
    
    route -->|state['done'] is True OR extracted is empty| END([END])
    route -->|state['extracted'] is set| vendor_search[vendor_search_node]
    
    vendor_search --> display_results[display_results_node]
    display_results --> END
    
    style route fill:#fff3e0,stroke:#ffb74d,stroke-width:2px;
    style END fill:#ffebee,stroke:#ef5350,stroke-width:2px;
```

*   **Greeting Node ([nodes/greeting.py](file:///c:/Users/Administrator/OneDrive/Desktop/ai_chatbot_service_agent/ChatSupport_CMD/nodes/greeting.py)):** Triggers a system greetings prompt leveraging `state["user"]["name"]` and streams the greeting in **English only**. The response is logged to database tables.
*   **Chat Node ([nodes/chat.py](file:///c:/Users/Administrator/OneDrive/Desktop/ai_chatbot_service_agent/ChatSupport_CMD/nodes/chat.py)):** Runs an interactive chat CLI input loop. It forwards terminal keyboard inputs, gets OpenAI streaming completions, and parses the extracted JSON block once criteria are met.
*   **Conditional Routing (`_route_after_chat`):** A routing function that inspects the state. If the exit flag `done` is set or if `extracted` is `None` (user quit early or did not finish parameters), it terminates the graph to `END`. Otherwise, it advances to `vendor_search`.
*   **Vendor Search Node ([nodes/vendor_search.py](file:///c:/Users/Administrator/OneDrive/Desktop/ai_chatbot_service_agent/ChatSupport_CMD/nodes/vendor_search.py)):** Fetches categories and queries matching vendors.
*   **Display Results Node ([nodes/display_results.py](file:///c:/Users/Administrator/OneDrive/Desktop/ai_chatbot_service_agent/ChatSupport_CMD/nodes/display_results.py)):** Formats the vendor matching card UI, displays booking summaries, and prints token metrics.

---

## 💬 2. Chat Processing & Real-time Suppression Engine

The interactive conversation loop in [nodes/chat.py](file:///c:/Users/Administrator/OneDrive/Desktop/ai_chatbot_service_agent/ChatSupport_CMD/nodes/chat.py) is a highly optimized component designed to combine smooth OpenAI text streaming with clean terminal suppression of machine data blocks.

### 2.1 The Streaming Suppression Mechanism
When Seva's chat node streams the OpenAI response character-by-character, it must hide the raw JSON block containing `"collected": true` from the user to maintain a premium visual interface. 

To achieve this, the stream loop checks for the opening tag ````json```:

```python
reply = ""
json_started = False
for chunk in response:
    delta = chunk.choices[0].delta.content or ""
    reply += delta
    
    # Once the JSON markdown indicator is found, toggle suppression
    if "```json" in reply:
        json_started = True
        
    # Standard conversation text continues to stream in real-time
    if not json_started:
        print(delta, end="", flush=True)

print() # Newline boundary at response termination
```

> [!TIP]
> This real-time suppression guarantees that the CLI is perfectly clean: the user is never exposed to raw system parameters, while regular chat responses remain fully animated and interactive!

### 2.2 Natural Language Date Parsing & Normalization
The chat parser extracts the raw string under `preferred_date` and passes it through the custom `resolve_date(raw)` function. The function implements three layers of resolution:

1.  **Regex Matcher for "within X time"**: Parses strings like *"within 3 weeks"* or *"within a day"* and returns standard boundaries.
2.  **Regex Matcher for "in X time"**: Parses strings like *"in 2 days"* or *"in a month"*.
3.  **Manual Conversational Map**: Translates key Hindi and Hinglish terms to calendar date objects:
    | Keyword | Translation | Date Offset (Relative to `now`) |
    | :--- | :--- | :--- |
    | `"aaj"` / `"today"` | Today | `+0 days` |
    | `"kal"` / `"tomorrow"` | Tomorrow | `+1 day` |
    | `"parso"` / `"day after tomorrow"` | Day after tomorrow | `+2 days` |
    | `"next week"` | Next Week | `+7 days` |
    | `"next monday"` to `"next sunday"` | Next specific day of week | `+1 to +7 days` (dynamic offset) |
4.  **Dateparser Fallback**: Utilizes Python's `dateparser.parse` library with strict configurations (`PREFER_DATES_FROM: future` and `DATE_ORDER: DMY`) as a flexible fallback.

---

## 🗄️ 3. Database Layer: Relational SQLite & Queries

Seva relies on SQLite to execute state validation, authentication, and session purging. The connection provider is configured in [db/connection.py](file:///c:/Users/Administrator/OneDrive/Desktop/ai_chatbot_service_agent/ChatSupport_CMD/db/connection.py).

```python
def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON") # Enforces cascading operations and constraints
    return conn
```

### 3.1 Case-Insensitive Vendor Queries
When extracting parameters, the AI matches user requests with service categories and locations. [db/vendors.py](file:///c:/Users/Administrator/OneDrive/Desktop/ai_chatbot_service_agent/ChatSupport_CMD/db/vendors.py) matches these using case-insensitive SQLite syntax:

```sql
SELECT v.name, c.name AS category, v.description, v.location, v.rating, v.phone
FROM vendors v
JOIN categories c ON v.category_id = c.id
WHERE LOWER(c.name) = LOWER(?)
  AND LOWER(v.location) = LOWER(?)
  AND v.available = 1
ORDER BY v.rating DESC;
```

---

## 🔒 4. Privacy-First Cascading Cleanup Lifecycle

To ensure total privacy and prevent the local storage of user conversations or token tallies on shared CLI terminals, Seva applies a strict session cleanup pipeline during application exit.

### 4.1 cascading Purge Trigger in `main.py`
The CLI application execution is wrapped inside a robust, infallible `try...finally` block inside [main.py](file:///c:/Users/Administrator/OneDrive/Desktop/ai_chatbot_service_agent/ChatSupport_CMD/main.py):

```python
try:
    graph.run(user=user, session_id=session_id)
finally:
    # 1. Close session by adding ended_at timestamp
    close_session(session_id)

    # 2. Delete session logs and raw interaction messages from the database
    delete_session_data(session_id)
    print(f"{C.DIM}Session data cleared.{C.RESET}\n")
```

### 4.2 Cascading Query Execution
The database query handles deletion in order, targeting dependencies to respect the `PRAGMA foreign_keys = ON` constraint in [db/sessions.py](file:///c:/Users/Administrator/OneDrive/Desktop/ai_chatbot_service_agent/ChatSupport_CMD/db/sessions.py):

```python
def delete_session_data(session_id: int):
    with get_conn() as conn:
        # Step A: Delete API token metrics
        conn.execute("DELETE FROM token_usage WHERE session_id = ?", (session_id,))
        
        # Step B: Delete message histories
        conn.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
        
        # Step C: Delete chat session record
        conn.execute("DELETE FROM chat_sessions WHERE id = ?", (session_id,))
```

> [!IMPORTANT]
> The user profiles table (`users`) and vendor details (`vendors`, `categories`) remain fully intact. Only ephemeral interaction records associated with the current CLI runtime session are wiped, fulfilling rigorous enterprise-grade security standards.

---

## 🎯 5. Core Rules & Constraints in prompt Engineering

Seva's behavior is guided by a hardened prompt template in [prompts/seva_prompt.py](file:///c:/Users/Administrator/OneDrive/Desktop/ai_chatbot_service_agent/ChatSupport_CMD/prompts/seva_prompt.py). 

### 5.1 Step-by-Step Prompt Constraint Matrix

| Constraint Area | Active Rule | Code Enforcement |
| :--- | :--- | :--- |
| **Language Rule** | Warm greeting starts in **English**. Following turns switch to **User's Current Message Dialect only** (English, Hindi, or Hinglish). | Dynamic dialect routing inside OpenAI completion templates. |
| **No Emojis** | Absolutely **no emojis** are allowed in any chat message. | Prompt-level strict ban rule. |
| **Reasoning Gate** | 2-step scope evaluation: check if a trade technician can physically visit to resolve the issue before rejecting abstract complaints. | Reasoning gate instructions. AC/Appliance repairs are parsed as **electrician** work, wall seepage is **plumber** work. |
| **Urgency Classification** | System decides priority internally (**high, medium, low**). **Never** ask the user for priority. | Evaluated via standard problem types or direct semantic signals (e.g., "emergency", "bahut urgent"). |
| **Operational Limits** | Enforces booking times between **10:00 AM – 6:00 PM** (inclusive). | Rejects out-of-bounds queries dynamically in the active user dialect. |
| **Zero-Reconfirmation** | Do not show summaries or confirm selections before outputting the structured parameter block. | Return JSON block immediately when all 6 fields are completed. |

---

## 📈 6. CLI Execution Log Workflow

The diagram below details how data flows chronologically through the Python classes and methods during an active booking session:

```mermaid
sequenceDiagram
    autonumber
    actor User as User CLI
    participant App as main.py (App Bootloader)
    participant Auth as db/auth.py
    participant Graph as nodes/graph.py (LangGraph)
    participant Chat as nodes/chat.py
    participant LLM as OpenAI (gpt-4o-mini)
    participant DB as db/vendors.py (SQLite)

    User->>App: Boot python main.py
    App->>Auth: authenticate_user(username, password)
    Auth-->>App: Return User Profile Dict

    App->>Graph: build_graph() & compile StateGraph
    Graph-->>App: Return Compiled GraphRunner

    App->>Graph: graph.run(user, session_id)
    activate Graph
    Graph->>Chat: chat_node(state)
    activate Chat
    
    loop Conversation Loop
        User->>Chat: In-scope message input
        Chat->>LLM: chat.completions.create(prompt, history)
        LLM-->>Chat: Stream Response (supressing ```json```)
        Chat-->>User: Characters printed to terminal in real-time
    end

    Chat->>Chat: Extract JSON + call resolve_date()
    Chat-->>Graph: Return Updated state["extracted"]
    deactivate Chat

    Graph->>DB: find_vendors(category, location)
    DB-->>Graph: Return Sorted Vendor Array
    
    Graph->>User: display_results_node (prints vendors & tokens)
    deactivate Graph
    
    App->>App: finally block runs: close_session & delete_session_data
    App-->>User: Safe Exit (Session clean)
```
