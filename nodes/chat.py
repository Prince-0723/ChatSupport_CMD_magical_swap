"""
nodes/chat.py — Interactive chat loop node. Runs until AI returns collected JSON
                or the user types quit/exit/bye.
"""

import os
import re
import json
import time
from datetime import datetime, timedelta
from openai import OpenAI
import dateparser

from prompts import SYSTEM_PROMPT
from db.messages import save_message, log_tokens
from utils.terminal import C
from .state import ChatState

MODEL = "gpt-4o-mini"


def resolve_date(raw: str) -> str:
    """
    Natural language → DD-MM-YYYY or till DD-MM-YYYY.
    Handles Hindi terms, vague expressions, and standard date formats.
    Returns None if date cannot be resolved.
    """
    import re

    now = datetime.now()
    text = raw.strip().lower()

    # ── "within X unit" — regex se handle karo ──────────────────────────────
    within_match = re.search(
        r"within\s+(\d+|a|an|one|two|three|four|five|six|seven|eight|nine|ten)\s+(day|week|month|year)s?",
        text,
    )
    if within_match:
        word_to_num = {
            "a": 1,
            "an": 1,
            "one": 1,
            "two": 2,
            "three": 3,
            "four": 4,
            "five": 5,
            "six": 6,
            "seven": 7,
            "eight": 8,
            "nine": 9,
            "ten": 10,
        }
        qty_raw = within_match.group(1)
        qty = int(qty_raw) if qty_raw.isdigit() else word_to_num.get(qty_raw, 1)
        unit = within_match.group(2)
        delta_map = {
            "day": timedelta(days=qty),
            "week": timedelta(weeks=qty),
            "month": timedelta(days=qty * 30),
            "year": timedelta(days=qty * 365),
        }
        dt = now + delta_map[unit]
        return f"till {dt.strftime('%d-%m-%Y')}"

    # ── "in X unit" — regex se handle karo ──────────────────────────────────
    in_match = re.search(
        r"\bin\s+(\d+|a|an|one|two|three|four|five|six|seven|eight|nine|ten)\s+(day|week|month|year)s?",
        text,
    )
    if in_match:
        word_to_num = {
            "a": 1,
            "an": 1,
            "one": 1,
            "two": 2,
            "three": 3,
            "four": 4,
            "five": 5,
            "six": 6,
            "seven": 7,
            "eight": 8,
            "nine": 9,
            "ten": 10,
        }
        qty_raw = in_match.group(1)
        qty = int(qty_raw) if qty_raw.isdigit() else word_to_num.get(qty_raw, 1)
        unit = in_match.group(2)
        delta_map = {
            "day": timedelta(days=qty),
            "week": timedelta(weeks=qty),
            "month": timedelta(days=qty * 30),
            "year": timedelta(days=qty * 365),
        }
        dt = now + delta_map[unit]
        return f"till {dt.strftime('%d-%m-%Y')}"

    # ── Exact / relative manual terms ────────────────────────────────────────
    manual = {
        "aaj": now,
        "kal": now + timedelta(days=1),
        "parso": now + timedelta(days=2),
        "today": now,
        "tomorrow": now + timedelta(days=1),
        "day after tomorrow": now + timedelta(days=2),
        "next week": now + timedelta(weeks=1),
        "next month": now + timedelta(days=30),
        "next year": now + timedelta(days=365),
        "end of month": (now.replace(day=1) + timedelta(days=32)).replace(day=1)
        - timedelta(days=1),
        "next monday": now + timedelta(days=(7 - now.weekday()) % 7 or 7),
        "next tuesday": now + timedelta(days=(8 - now.weekday()) % 7 or 7),
        "next wednesday": now + timedelta(days=(9 - now.weekday()) % 7 or 7),
        "next thursday": now + timedelta(days=(10 - now.weekday()) % 7 or 7),
        "next friday": now + timedelta(days=(11 - now.weekday()) % 7 or 7),
        "next saturday": now + timedelta(days=(12 - now.weekday()) % 7 or 7),
        "next sunday": now + timedelta(days=(13 - now.weekday()) % 7 or 7),
    }
    for key, dt in sorted(manual.items(), key=lambda x: len(x[0]), reverse=True):
        if key in text:
            return dt.strftime("%d-%m-%Y")

    # ── Fallback — dateparser ─────────────────────────────────────────────────
    dt = dateparser.parse(
        raw,
        settings={
            "PREFER_DATES_FROM": "future",
            "RELATIVE_BASE": now,
            "DATE_ORDER": "DMY",
        },
    )
    return dt.strftime("%d-%m-%Y") if dt else None


def _call_api(client, history: list, session_id: int, user_input: str):
    """Single API call with streaming. Returns (reply, extracted_or_None)."""
    history.append({"role": "user", "content": user_input})

    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=[{"role": "system", "content": SYSTEM_PROMPT}] + history,
                max_tokens=512,
                temperature=0.7,
                stream=True,
            )

            # reply = ""
            # for chunk in response:
            #     delta = chunk.choices[0].delta.content or ""
            #     print(delta, end="", flush=True)
            #     reply += delta

            # AFTER ✅ — pehle collect karo, phir decide karo
            # reply = ""
            # for chunk in response:
            #     delta = chunk.choices[0].delta.content or ""
            #     reply += delta  # sirf collect karo, print mat karo

            # # ab check karo
            # if '"collected": true' in reply:
            #     pass  # mat print karo — neeche resolved JSON print hoga
            # else:
            #     print(reply, end="", flush=True)  # normal reply — print karo

            reply = ""
            json_started = False
            for chunk in response:
                delta = chunk.choices[0].delta.content or ""
                reply += delta
                if "```json" in reply:  # ← jaise hi JSON shuru ho
                  json_started = True
                if not json_started:
                  print(delta, end="", flush=True)  # ← tab tak stream karo

            print()
            # Debug log the raw reply to see exactly what the model returned
            import logging
            logging.getLogger("nodes.chat").info(f"DEBUG RAW REPLY: {repr(reply)}")

            history.append({"role": "assistant", "content": reply})

            log_tokens(session_id, len(user_input.split()), len(reply.split()))
            save_message(session_id, "user", user_input, len(user_input.split()))
            save_message(session_id, "assistant", reply, len(reply.split()))

            extracted = None
            if "```json" in reply:
                try:
                    json_str = reply.split("```json")[1].split("```")[0].strip()
                    data = json.loads(json_str)
                    
                    # preferred_date → raw text ko actual date mein convert karo
                    raw_date = data.get("preferred_date", "")
                    if raw_date and raw_date != "null" and raw_date is not None:
                        resolved = resolve_date(raw_date)
                        if resolved:
                            data["preferred_date"] = resolved
                            
                    # ALWAYS print the JSON block for the user
                    corrected_json = json.dumps(data, indent=2)
                    print(f"\r```json\n{corrected_json}\n```")
                    
                    if data.get("collected"):
                        extracted = data
                except (json.JSONDecodeError, IndexError):
                    pass

            return reply, extracted

        except Exception as e:
            err = str(e)
            if ("429" in err or "rate_limit" in err.lower()) and attempt < 2:
                print(f"\n{C.YELLOW}Rate limit hit. Retrying in 30s...{C.RESET}")
                time.sleep(30)
                continue
            elif "getaddrinfo" in err or "ConnectError" in err:
                print(
                    f"\n{C.RED}Network error — check your internet connection.{C.RESET}"
                )
            else:
                print(f"\n{C.RED}API error: {e}{C.RESET}")
            history.pop()
            return None, None

    history.pop()
    return None, None


def chat_node(state: ChatState) -> ChatState:
    """Node 2: Interactive chat loop until booking data is collected."""
    client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))
    history = list(state["history"])
    session_id = state["session_id"]
    extracted = None

    while not extracted:
        try:
            user_input = input(f"{C.BOLD}You:{C.RESET} ").strip()
        except (KeyboardInterrupt, EOFError):
            return {**state, "history": history, "done": True}

        if user_input.lower() in ("quit", "exit", "bye"):
            print(f"\n{C.DIM}Goodbye!{C.RESET}")
            return {**state, "history": history, "done": True}

        if not user_input:
            continue

        print(f"\n{C.CYAN}{C.BOLD}Assistant:{C.RESET} ", end="", flush=True)
        reply, extracted = _call_api(client, history, session_id, user_input)
        print()

    return {**state, "history": history, "extracted": extracted}
