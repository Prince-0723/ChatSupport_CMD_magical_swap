# 🤖 Seva: Home Services Booking CLI Chatbot

Seva is an advanced, production-grade command-line interface (CLI) chatbot engineered to facilitate seamless home services booking in India. Built with Python, orchestrated by **LangGraph**, and powered by OpenAI's **GPT-4o-mini**, Seva acts as a smart virtual assistant that guides authenticated users through identifying, planning, and matching with local service professionals (Plumbing, Electrical, Cleaning, Carpentry, and Painting).

---

## 🌟 Key Features

*   **State Machine Orchestration (LangGraph):** Employs a robust, deterministic state machine pattern to coordinate user interaction, conversational context, database search, and result visualization.
*   **Context-Aware Identity & Authentication:** Secure terminal login mechanism connected to an SQLite backend. Recognizes returning users and personalizes conversation flow based on profile defaults (e.g., home city).
*   **Dual-Language & Dialect Conversational Engine:** Sophisticated multilingual capability natively supporting English, Hindi, and Hinglish. Detects context dynamically without leaking state across messages, adapting formality or slang organically.
*   **Hardened Scope Determination & Reasoning:** Utilizes two-step LLM chain reasoning. Translates complex, abstract queries (e.g., "Fridge is not cooling") to correct trade categorizations (e.g., Electrician), while gracefully rejecting and redirecting out-of-scope requests.
*   **Smart Slot & Timing Validation:** Enforces operational bounds (10:00 AM – 6:00 PM) for bookings, correcting user input interactively in their active dialect.
*   **Natural Language Date Normalization:** Seamlessly processes relative date strings (e.g., `"aaj"`, `"kal"`, `"next Monday"`, `"within 3 weeks"`) into standard `DD-MM-YYYY` formats via custom regex filters and `dateparser`.
*   **Persistent SQLite Backend:** Full database tracking for users, vendor options, chat session histories, and token consumption statistics.
*   **Privacy-First Session Purging:** An automated database cleanup pipeline that purges active session logs and message records upon exit while keeping core user profiles secure.

---

## 📁 Repository Directory Layout

The application is structured into modular, single-responsibility layers:

```
ChatSupport_CMD/
│
├── main.py                 # Core application bootloader, CLI authentication, and session teardown
├── requirements.txt        # Third-party dependencies (LangGraph, OpenAI, Dateparser, Dotenv)
├── schema.sql              # Relational SQLite schema definition and comprehensive vendor seeds
├── chatbot.db              # SQLite Database file (instantiated dynamically on runtime initialization)
│
├── nodes/                  # LangGraph state machine components and workflow controllers
│   ├── __init__.py         # Module initialization
│   ├── state.py            # TypedDict definition representing the shared graph memory (ChatState)
│   ├── graph.py            # Compiler building the state graph and routing logic (GraphRunner)
│   ├── greeting.py         # Greeting Node: Synthesizes a personalized starting message based on user profile
│   ├── chat.py             # Chat Node: Interactive LLM-streaming chat loop gathering service parameters
│   ├── vendor_search.py    # Search Node: SQLite queries selecting available local providers
│   └── display_results.py  # Results Node: Formats booking metadata, lists matching vendors, and reports tokens
│
├── db/                     # Data access layer (DAL) containing SQL queries and transactions
│   ├── __init__.py         # Package exports
│   ├── connection.py       # SQLite connection manager and initial schema applicator
│   ├── auth.py             # User verification queries against stored credentials
│   ├── sessions.py         # Session lifecycle management, token aggregation, and purging hooks
│   ├── messages.py         # Message logging and raw token tracking records
│   └── vendors.py          # Category listing and targeted vendor lookup functions
│
├── prompts/                # Prompt Engineering assets
│   ├── __init__.py         # Module initialization
│   └── seva_prompt.py      # Master prompt containing strict formatting guidelines, rules, and examples
│
└── utils/                  # Shared CLI utilities and visual formatting tools
    ├── __init__.py         # Package exports
    └── terminal.py         # Color escapes (ANSI), layout banners, and terminal line dividers
```

---

## 🚀 Setup & Installation

### 1. Prerequisites
Ensure you have **Python 3.9** or higher installed on your system.

### 2. Clone and Setup Environment
Navigate to the root directory and create a virtual environment:

```bash
# Create Python Virtual Environment
python -m venv venv

# Activate Virtual Environment (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Activate Virtual Environment (Windows CMD)
.\venv\Scripts\activate.bat

# Activate Virtual Environment (macOS/Linux)
source venv/bin/activate
```

### 3. Install Dependencies
Install all required libraries specified in the dependency manifest:

```bash
pip install -r requirements.txt
```

*Note: Core packages include `langgraph`, `openai`, `dateparser`, `python-dotenv`, and `sqlite3` (built-in).*

### 4. Configure Environment Variables
Copy the template environment file and insert your OpenAI API Key:

```bash
cp .env.example .env
```

Open `.env` in your editor and configure the variable:
```env
OPENAI_API_KEY=sk-proj-YOUR-ACTUAL-OPENAI-KEY-HERE
```

---

## 🎮 How to Run

Execute the main controller from your terminal:

```bash
python main.py
```

### 👥 Interactive Demo Accounts
Use one of the seeded accounts to bypass authentication:

| Username | Password | Account Name | Location Default |
| :--- | :--- | :--- | :--- |
| **rahul** | `rahul123` | Rahul Sharma | Indore |
| **priya** | `priya123` | Priya Verma | Bhopal |
| **admin** | `admin123` | Admin User | Mumbai |

---

## 📖 Practical Usage Flow

Here is a standard interaction showing the operational flow of Seva:

1.  **Authentication Block:**
    *   The user boots Python. The program initializes `chatbot.db` if it's missing, loads seeds, and prints a login prompt.
    *   Enter credentials (e.g., `rahul` / `rahul123`).

2.  **Dashboard Info:**
    *   Upon validation, Seva welcomes the user and prints profile information, lists active service categories, and details available locations.

3.  **Active Greeting (Node 1):**
    *   Seva introduces itself in English, personalizing with the user's name: *"Hi Rahul! I am Seva. How can I assist you with your home services today?"*

4.  **Interactive Conversation (Node 2):**
    *   **User:** *"mere ghar ka ac cool nahi kar raha hai"* (Hinglish dialect)
    *   **Seva (Internal Reason):** Air conditioner cooling issue = **Electrician** work.
    *   **Seva (Response in Hinglish):** *"Oh, AC thanda nahi kar raha? Main samajh gaya. Main ek electrician book karne mein aapki help kar sakta hoon. Aap kis date par service chahte hain?"*
    *   **User:** *"kal shaam ko 4 baje"* (Hinglish relative parameters)
    *   **Seva (Response):** Normalizes `"kal"` to `tomorrow's date`, extracts `"4pm"`, and compiles the structured JSON data blocks.

5.  **Vendor Routing & SQL Lookup (Node 3):**
    *   Once the parameters match all 6 fields, Seva shuts down the conversational window, parses the values, and calls the SQLite database.
    *   SQL Query executes: `WHERE category='electrician' AND location='Indore' AND available=1`

6.  **Results & Summary Display (Node 4):**
    *   The console displays structured matching vendors sorted by review rating.
    *   A consolidated booking ticket summary and final session token metrics are printed.
    *   The database runs a safe session purge, deleting temporary session history to protect privacy while preserving main user table rows.
