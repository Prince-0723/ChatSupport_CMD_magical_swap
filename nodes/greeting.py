"""
nodes/greeting.py — Sends the opening greeting via OpenAI.
"""

import os
import time
import json
from openai import OpenAI

from prompts import SYSTEM_PROMPT
from db.messages import save_message, log_tokens
from utils.terminal import C
from .state import ChatState

MODEL = "gpt-4o-mini"


def greeting_node(state: ChatState) -> ChatState:
    """Node 1: Generate and print the opening greeting."""
    client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))
    user = state["user"]
    session_id = state["session_id"]

    msg = (
        f"User profile: Name={user['name']}, City={user['city']}, "
        f"Email={user['email']}. "
        f"Say a short greeting and ask what service they need today."
    )

    history = [{"role": "user", "content": msg}]

    print(f"{C.CYAN}{C.BOLD}Assistant:{C.RESET} ", end="", flush=True)

    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model=MODEL,
                messages=[{"role": "system", "content": SYSTEM_PROMPT}] + history,
                max_tokens=512,
                temperature=0.7,
                stream=True,
            )
            reply = ""
            json_started = False
            for chunk in response:
                delta = chunk.choices[0].delta.content or ""
                reply += delta
                if "```json" in reply:
                    json_started = True
                if not json_started:
                    print(delta, end="", flush=True)

            print()
            # Debug log the raw reply to see exactly what the model returned
            import logging
            logging.getLogger("nodes.greeting").info(f"DEBUG RAW REPLY: {repr(reply)}")

            history.append({"role": "assistant", "content": reply})
            log_tokens(session_id, len(msg.split()), len(reply.split()))
            save_message(session_id, "user", "[greeting]", len(msg.split()))
            save_message(session_id, "assistant", reply, len(reply.split()))

            if "```json" in reply:
                try:
                    json_str = reply.split("```json")[1].split("```")[0].strip()
                    data = json.loads(json_str)
                    corrected_json = json.dumps(data, indent=2)
                    print(f"\r```json\n{corrected_json}\n```")
                except Exception:
                    pass

            return {**state, "history": history}

        except Exception as e:
            err = str(e)
            if ("429" in err or "rate_limit" in err.lower()) and attempt < 2:
                print(f"\n{C.YELLOW}Rate limit hit. Retrying in 30s...{C.RESET}")
                time.sleep(30)
                continue
            print(f"\n{C.RED}API error: {e}{C.RESET}")
            return {**state, "history": history, "done": True}

    return {**state, "history": history, "done": True}
