"""
tests/test_question_generator.py — Unit tests for the MissingFieldQuestionGenerator node and routing.
"""
import pytest
from nodes.missing_field_question_generator import (
    missing_field_question_generator_node,
    route_after_question_generation
)

def test_question_generator_single_missing():
    state = {
        "missing_fields": ["address"],
        "missing_information": True
    }
    res = missing_field_question_generator_node(state)
    assert res["requires_user_input"] is True
    assert len(res["questions"]) == 1
    assert res["questions"][0] == "What is your address?"

def test_question_generator_multiple_missing():
    state = {
        "missing_fields": ["city", "email"],
        "missing_information": True
    }
    res = missing_field_question_generator_node(state)
    assert res["requires_user_input"] is True
    assert len(res["questions"]) == 2
    assert res["questions"][0] == "Which city do you live in?"
    assert res["questions"][1] == "What is your email address?"

def test_question_generator_no_missing():
    state = {
        "missing_fields": [],
        "missing_information": False
    }
    res = missing_field_question_generator_node(state)
    assert res["requires_user_input"] is False
    assert len(res["questions"]) == 0

def test_question_generator_routing():
    # requires user input -> collect_user_input
    state_with_input = {"requires_user_input": True}
    assert route_after_question_generation(state_with_input) == "collect_user_input"
    
    # no input required -> greeting
    state_no_input = {"requires_user_input": False}
    assert route_after_question_generation(state_no_input) == "greeting"
