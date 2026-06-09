"""
nodes/missing_field_question_generator.py — A new independent LangGraph node that generates user-friendly questions for missing fields.
"""
import logging
from typing import TypedDict, Optional, Dict, Any, List
from nodes.state import ChatState

# Setup logger for this node
logger = logging.getLogger("nodes.missing_field_question_generator")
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

# ── Deterministic Templates ───────────────────────────────────────────────────

FIELD_QUESTION_TEMPLATES = {
    "address": "What is your address?",
    "city": "Which city do you live in?",
    "email": "What is your email address?",
    "name": "What is your name?",
    "state": "Which state do you live in?",
    "country": "Which country do you live in?",
    "pincode": "What is your pincode?",
    "pan": "What is your PAN number?",
    "phone": "What is your phone number?"
}

# ── State Schema Updates ──────────────────────────────────────────────────────

class QuestionGeneratorState(TypedDict, total=False):
    """
    Keys that this module adds or expects in the LangGraph state.
    """
    requires_user_input: Optional[bool]
    questions: Optional[List[str]]

# ── LangGraph Node ────────────────────────────────────────────────────────────

def missing_field_question_generator_node(state: ChatState) -> Dict[str, Any]:
    """
    LangGraph node: MissingFieldQuestionGenerator
    
    Responsibilities:
    1. Read missing_fields and missing_information from graph state.
    2. Map missing fields to user-friendly questions using deterministic templates.
    3. Return requires_user_input flag and the list of generated questions.
    4. Does not call LLM.
    5. Updates state only.
    """
    logger.info("Starting MissingFieldQuestionGenerator node execution.")
    
    missing_fields = state.get("missing_fields") or []
    missing_information = state.get("missing_information", False)
    
    if missing_information and not missing_fields:
        logger.warning("QuestionGenerator: missing_information is True but missing_fields list is empty.")
        
    questions = []
    for field in missing_fields:
        template = FIELD_QUESTION_TEMPLATES.get(field.lower())
        if template:
            questions.append(template)
        else:
            questions.append(f"Please provide your {field}.")
            
    requires_input = len(questions) > 0
    
    logger.info(f"QuestionGenerator result: requires_input={requires_input}, questions={questions}")
    
    return {
        "requires_user_input": requires_input,
        "questions": questions
    }

# ── Routing Logic ─────────────────────────────────────────────────────────────

def route_after_question_generation(state: ChatState) -> str:
    """
    Conditional edge routing logic:
    If requires_user_input is True, route to a node for collecting inputs.
    Otherwise, continue to greeting.
    """
    if state.get("requires_user_input") is True:
        return "collect_user_input"
    return "greeting"
