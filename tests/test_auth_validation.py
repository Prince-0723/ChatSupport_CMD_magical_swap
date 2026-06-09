"""
tests/test_auth_validation.py — Integration tests for profile validation and completion flows.
"""
import pytest
import os
import json
from user_db import get_user_repository, get_user_service
from nodes.profile_collector_graph import build_profile_collector_graph

@pytest.fixture
def setup_test_env(monkeypatch, tmp_path):
    test_json = tmp_path / "test_sample_users.json"
    
    test_users = [
        {
            "user_id": "USR101",
            "name": "Test User One",
            "email": "test1@example.com",
            "phone": "+919999999101",
            "address": "123 Test St",
            "city": "Indore",
            "state": "Madhya Pradesh",
            "country": "India",
            "pincode": "452001",
            "pan": "TEST100001",
            "created_at": "2026-06-03T12:00:00Z"
        },
        {
            "user_id": "USR102",
            "name": "Test User Two",
            "email": "test2@example.com",
            "phone": "+919999999102",
            "address": "",
            "city": "Indore",
            "state": "Madhya Pradesh",
            "country": "India",
            "pincode": "452002",
            "pan": "TEST100002",
            "created_at": "2026-06-03T12:00:00Z"
        },
        {
            "user_id": "USR103",
            "name": "Test User Three",
            "email": "test3@example.com",
            "phone": "+919999999103",
            "address": "456 Test St",
            "city": "",
            "state": "Madhya Pradesh",
            "country": "India",
            "pincode": "452003",
            "pan": "TEST100003",
            "created_at": "2026-06-03T12:00:00Z"
        },
        {
            "user_id": "USR104",
            "name": "Test User Four",
            "email": "test4@example.com",
            "phone": "+919999999104",
            "address": "789 Test St",
            "city": "Indore",
            "state": "Madhya Pradesh",
            "country": "India",
            "pincode": "",
            "pan": "TEST100004",
            "created_at": "2026-06-03T12:00:00Z"
        },
        {
            "user_id": "USR105",
            "name": "Test User Five",
            "email": "test5@example.com",
            "phone": "+919999999105",
            "address": "",
            "city": "",
            "state": "Madhya Pradesh",
            "country": "India",
            "pincode": "452005",
            "pan": "TEST100005",
            "created_at": "2026-06-03T12:00:00Z"
        }
    ]
    
    with open(test_json, "w", encoding="utf-8") as f:
        json.dump(test_users, f, indent=2)
        
    monkeypatch.setenv("DUMMY_DB_TYPE", "json")
    monkeypatch.setenv("DUMMY_JSON_PATH", str(test_json))
    
    return get_user_service("json")

def test_complete_user_directly_enters_chatbot(setup_test_env):
    # USR101 is fully complete
    graph = build_profile_collector_graph()
    config = {"configurable": {"thread_id": "test-thread-1"}}
    
    initial_state = {
        "user_id": "USR101",
        "user_profile": None,
        "profile_found": False,
        "address_valid": None,
        "address_validation": None,
        "missing_information": None,
        "missing_fields": [],
        "requires_user_input": None,
        "questions": [],
        "user_input": None
    }
    
    final_state = graph.invoke(initial_state, config)
    assert final_state["address_valid"] is True
    assert final_state["missing_information"] is False
    assert final_state["requires_user_input"] is False
    assert len(final_state["missing_fields"]) == 0

def test_incomplete_user_missing_address(setup_test_env):
    # USR102 is missing address (street)
    graph = build_profile_collector_graph()
    config = {"configurable": {"thread_id": "test-thread-2"}}
    
    initial_state = {
        "user_id": "USR102",
        "user_profile": None,
        "profile_found": False,
        "address_valid": None,
        "address_validation": None,
        "missing_information": None,
        "missing_fields": [],
        "requires_user_input": None,
        "questions": [],
        "user_input": None
    }
    
    # First invocation: must halt before wait_for_user_input asking for address
    graph.invoke(initial_state, config)
    state_info = graph.get_state(config)
    assert "wait_for_user_input" in state_info.next
    assert state_info.values["missing_fields"] == ["address"]
    assert state_info.values["questions"][0] == "What is your address?"
    
    # Update state with the missing address and resume
    graph.update_state(config, {"user_input": "New Street Address"})
    graph.invoke(None, config)
    
    # Check if the database updated and the profile is now valid
    final_state = graph.get_state(config).values
    assert final_state["address_valid"] is True
    assert final_state["missing_information"] is False
    
    profile = get_user_service("json").fetch_user_profile("USR102")
    assert profile["data"]["address"] == "New Street Address"

def test_incomplete_user_missing_city(setup_test_env):
    # USR103 is missing city
    graph = build_profile_collector_graph()
    config = {"configurable": {"thread_id": "test-thread-3"}}
    
    initial_state = {
        "user_id": "USR103",
        "user_profile": None,
        "profile_found": False,
        "address_valid": None,
        "address_validation": None,
        "missing_information": None,
        "missing_fields": [],
        "requires_user_input": None,
        "questions": [],
        "user_input": None
    }
    
    # First invocation: must halt asking for city
    graph.invoke(initial_state, config)
    state_info = graph.get_state(config)
    assert "wait_for_user_input" in state_info.next
    assert state_info.values["missing_fields"] == ["city"]
    assert state_info.values["questions"][0] == "Which city do you live in?"
    
    # Update and resume
    graph.update_state(config, {"user_input": "Indore"})
    graph.invoke(None, config)
    
    # Revalidate
    final_state = graph.get_state(config).values
    assert final_state["address_valid"] is True
    
    profile = get_user_service("json").fetch_user_profile("USR103")
    assert profile["data"]["city"] == "Indore"

def test_incomplete_user_missing_pincode(setup_test_env):
    # USR104 is missing pincode
    graph = build_profile_collector_graph()
    config = {"configurable": {"thread_id": "test-thread-4"}}
    
    initial_state = {
        "user_id": "USR104",
        "user_profile": None,
        "profile_found": False,
        "address_valid": None,
        "address_validation": None,
        "missing_information": None,
        "missing_fields": [],
        "requires_user_input": None,
        "questions": [],
        "user_input": None
    }
    
    # First invocation: must halt asking for pincode
    graph.invoke(initial_state, config)
    state_info = graph.get_state(config)
    assert "wait_for_user_input" in state_info.next
    assert state_info.values["missing_fields"] == ["pincode"]
    assert state_info.values["questions"][0] == "What is your pincode?"
    
    # Update and resume
    graph.update_state(config, {"user_input": "452001"})
    graph.invoke(None, config)
    
    # Revalidate
    final_state = graph.get_state(config).values
    assert final_state["address_valid"] is True
    
    profile = get_user_service("json").fetch_user_profile("USR104")
    assert profile["data"]["pincode"] == "452001"

def test_incomplete_user_missing_address_and_city(setup_test_env):
    # USR105 is missing address and city
    graph = build_profile_collector_graph()
    config = {"configurable": {"thread_id": "test-thread-5"}}
    
    initial_state = {
        "user_id": "USR105",
        "user_profile": None,
        "profile_found": False,
        "address_valid": None,
        "address_validation": None,
        "missing_information": None,
        "missing_fields": [],
        "requires_user_input": None,
        "questions": [],
        "user_input": None
    }
    
    # First loop: asks for address
    graph.invoke(initial_state, config)
    state_info = graph.get_state(config)
    assert "wait_for_user_input" in state_info.next
    assert state_info.values["missing_fields"] == ["address", "city"]
    assert state_info.values["questions"][0] == "What is your address?"
    
    # Provide address
    graph.update_state(config, {"user_input": "Plot 99, Vijay Nagar"})
    graph.invoke(None, config)
    
    # Second loop: asks for city
    state_info = graph.get_state(config)
    assert "wait_for_user_input" in state_info.next
    assert state_info.values["missing_fields"] == ["city"]
    assert state_info.values["questions"][0] == "Which city do you live in?"
    
    # Provide city
    graph.update_state(config, {"user_input": "Indore"})
    graph.invoke(None, config)
    
    # Finished
    final_state = graph.get_state(config).values
    assert final_state["address_valid"] is True
    assert len(final_state["missing_fields"]) == 0
    
    profile = get_user_service("json").fetch_user_profile("USR105")
    assert profile["data"]["address"] == "Plot 99, Vijay Nagar"
    assert profile["data"]["city"] == "Indore"
