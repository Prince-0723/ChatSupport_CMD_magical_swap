# 🔄 Seva: Application Runtime & Conversation Flow

This document details the end-to-end operational lifecycle, execution flow, decision trees, and internal validation checks that govern how Seva manages user interactions from boot to final session teardown.

---

## ── Application Execution Lifecycle ────────────────

When a user interacts with Seva, the system moves through a well-defined sequence of setup, execution, and cleanup phases:

```mermaid
flowchart TD
    Start([1. Boot: python main.py]) --> DBInit[2. db.connection.init_db]
    DBInit --> Schema[Apply schema.sql & seed data]
    Schema --> Login{3. Login loop: auth.py}
    
    Login -->|Invalid x3| Terminate[Exit program]
    Login -->|Valid| CreateSession[4. db.sessions.create_session]
    
    CreateSession --> PrintDashboard[5. Display profile defaults & service status]
    PrintDashboard --> BuildGraph[6. Build LangGraph: graph.py]
    
    BuildGraph --> RunGraph[7. Graph invocation with initial state]
    
    subgraph Active Graph Loop
        RunGraph --> GNode[8. greeting_node]
        GNode --> CNode[9. chat_node loop]
        CNode --> Stream[Stream OpenAI reply chunk-by-chunk]
        Stream --> CheckExtracted{Is JSON block returned?}
        CheckExtracted -->|No / Normal Reply| CNode
        CheckExtracted -->|Yes: collected=true| ResolveDate[10. Normalize preferred_date]
        ResolveDate --> RouteAfter{_route_after_chat}
    end

    RouteAfter -->|done=True / extracted=None| CleanupHook[13. Finally block: Teardown]
    RouteAfter -->|extracted details loaded| VNode[11. vendor_search_node: SQL Query]
    VNode --> DNode[12. display_results_node]
    DNode --> CleanupHook

    CleanupHook --> CloseSession[db.sessions.close_session]
    CloseSession --> DeleteLogs[db.sessions.delete_session_data]
    DeleteLogs --> End([14. Process Exit])

    style Active Graph Loop fill:#f9f9f9,stroke:#03a9f4,stroke-width:2px;
    style CleanupHook fill:#ffebee,stroke:#ef5350,stroke-width:1px;
```

---

## ── Step-by-Step Runtime Description ──────────────

### Phase 1: Bootstrap and Initialization
*   **Database Synchronization:** `main.py` invokes `init_db()`. This inspects `chatbot.db` and applies `schema.sql` using SQLite's `executescript()`, loading preconfigured categories, users, and detailed vendor lists.
*   **Authentication Checkpoint:** The CLI prompts the user for credentials. `auth.authenticate_user(username, password)` matches username and password values against records in the `users` table.
*   **Active Session Registration:** On successful authentication, `create_session(user_id)` generates a unique session ID (`chat_sessions.id`) and prints a startup dashboard containing available categories, the user's city default, and search options.

### Phase 2: Orchestrated Conversational Interface
*   **State Setup:** LangGraph compiles nodes, injecting the logged-in user profile, session ID, empty history array, and state flags into the graph's shared memory (`ChatState`).
*   **personalized Greeting Node:** `greeting_node` synthesizes user profile details, triggers a prompt request, and streams a custom opening line to the terminal.
*   **Interactive Input Loop:** `chat_node` remains active until all data is collected or a termination keyword (`quit`, `exit`, `bye`) is captured:
    *   **Interactive Input:** The system accepts keyboard inputs.
    *   **OpenAI Connection:** Forwards the session history and master system prompt to `gpt-4o-mini` with streaming enabled.
    *   **Chunk Processing:** Renders the text stream to the terminal character-by-character. If the response starts outputting JSON contents (marked by the markdown tag ````json```), the terminal suppresses the printing of raw blocks to keep the user interface clean.

### Phase 3: Field Verification and Extraction
*   **JSON Collection Check:** Once the model identifies that it has collected all required details, it returns a formatted JSON block containing `"collected": true`.
*   **Targeted Parameter Extraction:** The application extracts the JSON block from the assistant's reply and parses it:
    *   **Service Category Mapping:** Translates the user's request into one of the 5 supported categories: `plumbing`, `electrician`, `cleaning`, `carpentry`, `painting`.
    *   **Location Determination:** Standardizes the location. If the user mentions a city different from their profile default, the agent asks for confirmation before updating the parameter.
    *   **Relative Date Resolution:** Passes the `preferred_date` value through the `resolve_date(raw)` engine. This parses conversational inputs (like *"kal"*, *"next week"*, *"within 3 days"*) into standardized `DD-MM-YYYY` formats.
    *   **Urgency Evaluation:** Evaluates the user's request details and urgency flags (like *"urgent"*, *"emergency"*) to automatically assign a priority tier: `high`, `medium`, or `low`.
    *   **Operational Time Validation:** Confirms the requested booking time falls within the standard window (10:00 AM to 6:00 PM).

### Phase 4: Database Search and Display
*   **Deterministic Routing:** The conditional edge `_route_after_chat` checks the state variables:
    *   If the user exited, the graph transitions directly to `END`.
    *   If valid parameters were successfully parsed, it routes to `vendor_search_node`.
*   **Active SQL Search:** `vendor_search_node` executes a relational query utilizing case-insensitive lookups for category and location against active records in the database.
*   **Result Display:** `display_results_node` outputs matching vendor profiles ordered by review rating, prints a consolidated booking summary, and lists final token statistics.

### Phase 5: Safe Teardown
*   **Finally Execution Block:** To guarantee execution even in the event of unexpected terminal closures or errors, the graph execution is wrapped in a `try...finally` block inside `main.py`.
*   **Session Termination:** Updates `chat_sessions.ended_at` with the current timestamp.
*   **Privacy Cleanup:** Triggers `delete_session_data(session_id)`. This cascading query purges temporary tables (`token_usage`, `messages`, and `chat_sessions` records) matching the session ID. The core user profiles in the `users` table remain secure.

---

## ── Conversational Scope & Verification Trees ─────

Seva uses strict logic patterns to handle out-of-scope requests, validate scheduling times, and confirm locations:

### 1. In-Scope Reasoning Gate (Two-Step Evaluation)
To prevent incorrect rejections of complex home service requests, Seva uses a **Reasoning Gate** before applying boundaries.

```
                    [ User Input Received ]
                               │
               ( Step 1: Reasoning Gate Check )
     "Can a plumber, electrician, cleaner, carpenter, or painter
      physically visit the home to repair or work on this?"
                      /                 \
                    YES                  NO
                    /                     \
       [ IN SCOPE: Classify Trade ]    [ OUT OF SCOPE ]
       - AC not cooling → Electrician   - "Order a pizza"
       - Termites in wood → Carpenter   - "Book a flight"
       - TV screen cracked → Electrician - "Write python code"
                    │                              │
          (Proceed to Chat Loop)        (Step 2: Graceful Rejection)
                                        1. Warm acknowledgement
                                        2. Politely state limits
                                        3. Redirect to home services
```

*   **Rejection Sample (Hindi User):**
    *   **User:** *"mujhe ek flight ticket book karni hai delhi ki"*
    *   **Seva:** *"Main samajh sakti hoon aapko Delhi ke liye flight ticket chahiye, par main sirf ghar ki repairs jaise plumbing, cleaning aur painting mein help kar sakti hoon. Kya ghar ke kisi kaam ke liye aapko help chahiye?"*

---

### 2. Time-Slot Boundary Validation
Seva strictly enforces operational working hours (**10:00 AM to 6:00 PM**).

```
                  [ User suggests Preferred Time ]
                                 │
                   ( Within 10:00 AM - 6:00 PM? )
                      /                     \
                    YES                      NO
                    /                         \
      [ Parameter Accepted ]         [ Inform operational bounds ]
      - Examples: "11am", "4:30pm"   - Examples: "7am", "9pm", "night"
                                     - Response in user's active language
                                     - Prompt again for a valid window
```

*   **Validation Sample (Hinglish):**
    *   **User:** *"kal raat ko 9 baje bhej do kisi ko"*
    *   **Seva:** *"Humari home services subah 10:00 AM se shaam ke 6:00 PM tak hi available hoti hain. Kya aap in timings ke beech koi aur time choose kar sakte hain?"*

---

### 3. Location Verification Loop
When a user requests services in a location that does not match their registered default profile city, Seva triggers an confirmation loop:

```
               [ User mentions location or category ]
                                 │
                 ( Location matches profile city? )
                      /                     \
                    YES                      NO
                    /                         \
      [ Default Approved ]         [ Confirm New Target Location ]
      - Proceed to next field      - "Aapki profile city [Default] hai,
                                      kya aap [New] mein service chahte hain?"
                                   - Set location parameter on confirmation
```
