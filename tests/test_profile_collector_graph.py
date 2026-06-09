"""
tests/test_profile_collector_graph.py — Integration tests for the LangGraph human-in-the-loop validation loop.
"""
import pytest
import sqlite3
import json
import os
from user_db import get_user_repository, get_user_service
from nodes.profile_collector_graph import build_profile_collector_graph

@pytest.fixture
def setup_dummy_db(monkeypatch, tmp_path):
    # Setup test dummy DB using SQLite
    test_db = str(tmp_path / "test_collector.db")
    monkeypatch.setenv("DUMMY_DB_TYPE", "sqlite")
    monkeypatch.setenv("DUMMY_SQLITE_PATH", test_db)
    
    # Init and seed DB
    repo = get_user_repository("sqlite")
    
    # Insert a custom incomplete user for testing
    with repo._get_conn() as conn:
        conn.execute("DELETE FROM dummy_users WHERE user_id = 'USR001'")
        conn.execute("""
            INSERT INTO dummy_users (user_id, name, email, phone, address, city, state, country, pincode, pan, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            "USR001",
            "Rahul Sharma",
            "",            # Missing email!
            "+919876543210",
            "Flat 402, Sector 15",
            "",            # Missing city!
            "Maharashtra",
            "India",
            "400001",
            "ABCDE1234F",
            "2026-01-15T10:30:00Z"
        ))
        
    return repo

def test_profile_collector_complete_profile(setup_dummy_db, monkeypatch):
    # Retrieve USR002 who is fully complete
    graph = build_profile_collector_graph()
    config = {"configurable": {"thread_id": "thread-complete"}}
    
    initial_state = {
        "user": {},
        "session_id": 1,
        "history": [],
        "extracted": None,
        "vendors": None,
        "done": False,
        
        "user_id": "USR002",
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
    
    # Invoke. It should run straight to END because all fields are present
    final_state = graph.invoke(initial_state, config)
    
    # Verify it finished and no steps are next
    state_info = graph.get_state(config)
    assert len(state_info.next) == 0
    assert final_state["missing_information"] is False
    assert final_state["requires_user_input"] is False

def test_profile_collector_incomplete_loop(setup_dummy_db, monkeypatch):
    # USR001 is missing email and city
    graph = build_profile_collector_graph()
    config = {"configurable": {"thread_id": "thread-incomplete"}}
    
    initial_state = {
        "user": {},
        "session_id": 1,
        "history": [],
        "extracted": None,
        "vendors": None,
        "done": False,
        
        "user_id": "USR001",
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

    
    # 1. First run: should halt before wait_for_user_input asking for email
    graph.invoke(initial_state, config)
    
    state_info = graph.get_state(config)
    assert "wait_for_user_input" in state_info.next
    
    values = state_info.values
    assert values["missing_information"] is True
    assert values["requires_user_input"] is True
    assert values["missing_fields"] == ["email", "city"]
    assert values["questions"][0] == "What is your email address?"
    
    # 2. Provide the email input and resume
    graph.update_state(config, {"user_input": "rahul.new@example.com"})
    graph.invoke(None, config)
    
    # 3. Second run: it should loop back, update email, revalidate, and halt asking for city
    state_info = graph.get_state(config)
    assert "wait_for_user_input" in state_info.next
    
    values = state_info.values
    assert values["missing_fields"] == ["city"]
    assert values["questions"][0] == "Which city do you live in?"
    
    # Verify email was updated in the DB
    service = get_user_service()
    profile = service.fetch_user_profile("USR001")
    assert profile["success"] is True
    assert profile["data"]["email"] == "rahul.new@example.com"
    assert profile["data"]["city"] == ""
    
    # 4. Provide the city input and resume
    graph.update_state(config, {"user_input": "Mumbai"})
    graph.invoke(None, config)
    
    # 5. Third run: it loops back, updates city, revalidates, and finishes successfully
    state_info = graph.get_state(config)
    assert len(state_info.next) == 0
    
    # Verify final DB profile
    profile = service.fetch_user_profile("USR001")
    assert profile["success"] is True
    assert profile["data"]["email"] == "rahul.new@example.com"
    assert profile["data"]["city"] == "Mumbai"
