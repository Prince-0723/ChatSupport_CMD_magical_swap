# 🗺️ Seva: Technical Implementation Plan

This document reviews the completed milestones of the Seva Home Services CLI Chatbot and provides detailed implementation blueprints for future system extensions.

---

## ── Completed Milestones ━━━━━━━━━━━━━━━━━━━━━━━━━

The core framework of the Seva CLI Chatbot is fully implemented and tested. Below is a retrospective checklist of the building blocks already in place:

### 1. Database & Persistence Layer (100% Completed)
*   **Relational Schema:** Designed and tested SQLite schema containing constraints, indexes, and primary/foreign key mappings.
*   **Seed Data Generation:** Written comprehensive seed scripts representing real-world locations (Indore, Bhopal, Jabalpur, Gwalior, Ujjain, Mumbai) and structured service providers across all five trade classifications.
*   **Transactional Connection Manager:** Implemented contextual connection utilities (`get_conn()`) and connection hook initializers (`init_db()`) inside `db/connection.py`.

### 2. Conversational Engine & Context Parsing (100% Completed)
*   **Personalization:** Configured a system greeting node that leverages user profile metadata (e.g. name, registered default city) to personalize starting conversational prompts.
*   **Multilingual Input Processing:** Programmed dynamic detection and response handling across English, Hindi, and Hinglish.
*   **Interactive LLM Integration:** Connected OpenAI's streaming completion loops (`gpt-4o-mini`), rendering character-by-character output to the CLI while suppressing raw JSON structures.
*   **Relative Date Normalizer:** Developed a natural language date converter using custom regular expressions and the `dateparser` library. Successfully maps relative terms (such as *"kal"*, *"aaj"*, *"next week"*, *"within 2 days"*) into standardized `DD-MM-YYYY` formats.

### 3. LangGraph Workflow Orchestration (100% Completed)
*   **State Management:** Modeled the unified runtime variables within a structured dictionary state schema (`ChatState`).
*   **Flow Configuration:** Constructed a workflow graph building module connecting four nodes (`greeting`, `chat`, `vendor_search`, `display_results`) with strict conditional routing rules (`_route_after_chat`).
*   **Session Management & Safety Purging:** Programmed robust termination triggers wrapping execution blocks inside standard `try...finally` hooks. Automatically updates session timers and purges active database records (`messages` and `token_usage`) upon user exit to maintain security.

---

## ── Future Feature Blueprints ━━━━━━━━━━━━━━━━━━━━━

To extend the system beyond the CLI phase and support active commercial operations, three high-priority features have been designed. Below are their technical blueprints, database migrations, and file structure adjustments:

---

### FEATURE 1: Vendor Booking & Scheduling Engine

#### Objective
Enable users to complete actual bookings with their chosen vendors, persisting transactions in the database and preventing booking conflicts.

#### 1. SQL Schema Migration
Create a dedicated `bookings` table to track reservation parameters and status changes. Run this migration in `schema.sql`:

```sql
-- Create bookings status codes and table mapping
CREATE TABLE IF NOT EXISTS bookings (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id       INTEGER NOT NULL REFERENCES users(id),
    vendor_id     INTEGER NOT NULL REFERENCES vendors(id),
    session_id    INTEGER NOT NULL REFERENCES chat_sessions(id),
    booking_date  TEXT NOT NULL, -- Format: YYYY-MM-DD
    booking_time  TEXT NOT NULL, -- Format: HH:MM
    status        TEXT DEFAULT 'PENDING' CHECK(status IN ('PENDING', 'CONFIRMED', 'CANCELLED', 'COMPLETED')),
    created_at    TEXT DEFAULT (datetime('now')),
    UNIQUE(vendor_id, booking_date, booking_time) -- Enforce single booking per slot
);
```

#### 2. Architecture & State Flow Updates
*   **State Schema Modification (`nodes/state.py`):**
    ```python
    # Add booking reference to tracking state
    class ChatState(TypedDict):
        # ... existing state attributes ...
        selected_vendor_id: Optional[int] # Tracks user choice during selection
        booking_id: Optional[int]          # Tracks successful database reservation row
    ```
*   **New Graph Routing Logic (`nodes/graph.py`):**
    Update the routing mapping to run a booking confirm node prior to termination.
    ```
    [display_results] ──→ [prompt_booking_selection] ──→ [write_booking_record] ──→ END
    ```

#### 3. Core Component Implementation (`nodes/booking.py`)
Create a scheduling node module to parse selected vendor options and write records:

```python
import sqlite3
from db.connection import get_conn
from utils.terminal import C

def create_booking(user_id: int, vendor_id: int, session_id: int, date_str: str, time_str: str) -> int:
    """Inserts a new booking record, returning booking ID. Raises error on conflicts."""
    with get_conn() as conn:
        try:
            cur = conn.execute(
                """INSERT INTO bookings (user_id, vendor_id, session_id, booking_date, booking_time)
                   VALUES (?, ?, ?, ?, ?)""",
                (user_id, vendor_id, session_id, date_str, time_str)
            )
            return cur.lastrowid
        except sqlite3.IntegrityError:
            raise ValueError("Conflict: That time slot is already reserved for this vendor.")
```

---

### FEATURE 2: Multi-City & GPS Geocoding Expansion

#### Objective
Transition from broad city-level matching to precise distance-based coordinates, recommending the closest available vendor.

#### 1. SQL Schema Migration
Add latitude and longitude fields to the user and vendor tables.

```sql
-- Add geographical decimal coordinates
ALTER TABLE users ADD COLUMN latitude REAL;
ALTER TABLE users ADD COLUMN longitude REAL;

ALTER TABLE vendors ADD COLUMN latitude REAL;
ALTER TABLE vendors ADD COLUMN longitude REAL;
```

#### 2. Integration Architecture
Use a geocoding API (e.g. OpenStreetMap Nominatim or Google Maps API) to convert location inputs into coordinates, and compute distance to select the closest vendor.

```mermaid
graph LR
    Input[User Location Input] --> Geo[Geocoding API]
    Geo -->|Coords| Math[Haversine Formula Calculator]
    Math -->|Sort Distance| Results[Sorted Nearest Vendors]
```

#### 3. Haversine Distance Implementation (`utils/geo.py`)
Create a utility to calculate the distance between two coordinates in kilometers:

```python
import math

def calculate_haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calculates the circle distance between two points in kilometers."""
    R = 6371.0 # Earth's radius
    
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    
    a = (math.sin(delta_phi / 2.0) ** 2 +
         math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2.0) ** 2)
    c = 2.0 * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))
    
    return R * c
```

#### 4. Matching Logic Update (`db/vendors.py`)
Modify the vendor search function to filter by category, calculate distance, and return the nearest available vendors:

```python
def find_nearest_vendors(category: str, user_lat: float, user_lon: float, max_radius_km: float = 15.0) -> list:
    # 1. Fetch available vendors matching the category from SQL
    # 2. Calculate distance using calculate_haversine()
    # 3. Filter out vendors beyond max_radius_km
    # 4. Return list sorted ascending by distance
    pass
```

---

### FEATURE 3: Interactive User Feedback & Rating Loop

#### Objective
Enable users to rate and review vendors after service completion, dynamically recalculating the vendor's average rating.

#### 1. SQL Schema Migration
Create a `reviews` table and a database trigger to keep vendor ratings up-to-date:

```sql
-- Create Reviews relation
CREATE TABLE IF NOT EXISTS reviews (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id),
    vendor_id   INTEGER NOT NULL REFERENCES vendors(id),
    rating      INTEGER NOT NULL CHECK(rating BETWEEN 1 AND 5),
    comment     TEXT,
    created_at  TEXT DEFAULT (datetime('now'))
);

-- Trigger to dynamically update vendor rating on new review inserts
CREATE TRIGGER IF NOT EXISTS update_vendor_rating
AFTER INSERT ON reviews
BEGIN
    UPDATE vendors
    SET rating = (SELECT ROUND(AVG(rating), 1) FROM reviews WHERE vendor_id = NEW.vendor_id)
    WHERE id = NEW.vendor_id;
END;
```

#### 2. Workflow State Update
Add an evaluation node (`nodes/feedback.py`) to gather post-service feedback:

```python
from db.connection import get_conn

def submit_vendor_review(user_id: int, vendor_id: int, rating: int, comment: str):
    """Inserts review record, automatically triggering vendor average rating update."""
    with get_conn() as conn:
        conn.execute(
            """INSERT INTO reviews (user_id, vendor_id, rating, comment)
               VALUES (?, ?, ?, ?)""",
            (user_id, vendor_id, rating, comment)
        )
```

---

## ── Development Step-by-Step Task Breakdown ━━━━━━━━

Future developers should follow these steps to implement the planned extensions:

```
[ Phase 1: Scheduling Engine ]
  ├── Add bookings table to schema.sql
  ├── Create nodes/booking.py module
  └── Connect the booking confirmation node in nodes/graph.py

[ Phase 2: Geocoding Integration ]
  ├── Add coordinate fields to users and vendors tables
  ├── Build utils/geo.py distance calculator
  └── Update db/vendors.py to filter and sort by distance

[ Phase 3: Feedback Loop ]
  ├── Add reviews table and update_vendor_rating trigger to schema.sql
  ├── Implement nodes/feedback.py interactive prompt
  └── Add the feedback node to the final path in nodes/graph.py
```
