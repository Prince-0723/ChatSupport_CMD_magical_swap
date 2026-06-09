"""
nodes/final_llm_processor.py — Processes the final LLM call using the assembled context.
"""
import os
import logging
from typing import Dict, Any, List
from openai import OpenAI
from prompts import SYSTEM_PROMPT

# Setup logger
logger = logging.getLogger("nodes.final_llm_processor")
if not logger.handlers:
    import sys
    handler = logging.StreamHandler(sys.stdout)
    formatter = logging.Formatter(
        '[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False

REQUIRED_FIELDS = ["name", "email", "address", "city", "state", "country"]

FINAL_LLM_PROMPT_TEMPLATE = """You are Seva, a premium Home Services Booking Assistant in India.
You have successfully verified the user's profile and location details.

Validated User Context:
{context_str}

User message: {user_message}

Please address the user's request professionally and in the language/dialect of their message (English, Hindi, or Hinglish).
"""

def final_llm_processor_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    FinalLLMProcessor node:
    1. Read 'context' (or 'assembled_context') and 'user_message' (or last user message in history) from graph state.
    2. Check if all required fields are present. If missing, do not call LLM.
    3. Inject context into prompt template.
    4. Call OpenAI API.
    5. Return assistant response and update history.
    """
    logger.info("Starting FinalLLMProcessor node execution.")
    
    # 1. Extract context and required fields
    context = state.get("context") or state.get("assembled_context") or {}
    if not isinstance(context, dict):
        context = {}
        
    missing = [field for field in REQUIRED_FIELDS if not context.get(field)]
    
    if missing:
        logger.warning(f"FinalLLMProcessor: Required fields missing: {missing}. Skipping LLM call.")
        return {
            "llm_called": False,
            "requires_user_input": True
        }
        
    # 2. Extract user message
    user_message = state.get("user_message")
    if not user_message and state.get("history"):
        for msg in reversed(state["history"]):
            if isinstance(msg, dict) and msg.get("role") == "user":
                user_message = msg.get("content")
                break
                
    if not user_message:
        user_message = "Hello"
        logger.warning("FinalLLMProcessor: No user_message found in state or history. Defaulting to 'Hello'.")

    # 3. Format the context for prompt injection
    context_lines = []
    for k, v in context.items():
        context_lines.append(f"- {k.capitalize()}: {v}")
    context_str = "\n".join(context_lines)
    
    system_msg = f"{SYSTEM_PROMPT}\n\nValidated User Context:\n{context_str}\n\nUser message: {user_message}\n\nIMPORTANT: Do NOT append any JSON block to your response now. The booking is already fully complete. Just output your conversational final message."
    
    messages = [
        {"role": "system", "content": system_msg}
    ]
    
    # 4. Invoke LLM (OpenAI)
    client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY", ""))
    
    try:
        logger.info("Calling OpenAI LLM...")
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=messages,
            max_tokens=256,
            temperature=0.7
        )
        reply = response.choices[0].message.content or ""
        logger.info(f"OpenAI reply received: {reply}")
        
        # Update history
        history = list(state.get("history") or [])
        history.append({"role": "assistant", "content": reply})
        
        return {
            "llm_called": True,
            "llm_response": reply,
            "history": history,
            "requires_user_input": False
        }
    except Exception as e:
        logger.error(f"FinalLLMProcessor: Error during LLM call: {e}", exc_info=True)
        # Fallback response
        reply = "I apologize, but I encountered an error. How can I help you today?"
        history = list(state.get("history") or [])
        history.append({"role": "assistant", "content": reply})
        return {
            "llm_called": False,
            "llm_error": str(e),
            "llm_response": reply,
            "history": history,
            "requires_user_input": False
        }

# ── Routing Logic ─────────────────────────────────────────────────────────────

def route_after_final_llm(state: Dict[str, Any]) -> str:
    """
    Conditional edge routing logic:
    If required context fields are missing, route back to collection flow ("collect").
    Otherwise, end graph execution ("end").
    """
    context = state.get("context") or state.get("assembled_context") or {}
    if not isinstance(context, dict):
        context = {}
        
    missing = [field for field in REQUIRED_FIELDS if not context.get(field)]
    
    if missing:
        logger.info("route_after_final_llm: Required context missing. Routing to collect.")
        return "collect"
    
    logger.info("route_after_final_llm: Context complete. Routing to end.")
    return "end"
