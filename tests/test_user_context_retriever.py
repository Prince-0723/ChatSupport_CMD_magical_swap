"""
tests/test_user_context_retriever.py — Unit tests for the UserContextRetriever LangGraph node.
"""
import os
import pytest
from nodes.user_context_retriever import user_context_retriever_node

def test_user_context_retriever_success(monkeypatch, tmp_path):
    # Setup test dummy DB using SQLite
    test_db = str(tmp_path / "node_test.db")
    monkeypatch.setenv("DUMMY_DB_TYPE", "sqlite")
    monkeypatch.setenv("DUMMY_SQLITE_PATH", test_db)
    
    # We query for USR001 which is seeded on DB init
    state = {
        "user_id": "USR001",
        "user": {},
        "session_id": 1,
        "history": [],
        "extracted": None,
        "vendors": None,
        "done": False
    }
    
    result = user_context_retriever_node(state)
    assert result["profile_found"] is True
    assert result["user_profile"] is not None
    assert result["user_profile"]["user_id"] == "USR001"
    assert result["user_profile"]["name"] == "Rahul Sharma"
    assert result["user_profile"]["email"] == "rahul.sharma@example.com"
    assert result["user_profile"]["city"] == "Mumbai"

def test_user_context_retriever_not_found(monkeypatch, tmp_path):
    # Setup test dummy DB
    test_db = str(tmp_path / "node_test_missing.db")
    monkeypatch.setenv("DUMMY_DB_TYPE", "sqlite")
    monkeypatch.setenv("DUMMY_SQLITE_PATH", test_db)
    
    # We query for an unknown user id
    state = {
        "user_id": "USR_MISSING",
        "user": {},
        "session_id": 1,
        "history": [],
        "extracted": None,
        "vendors": None,
        "done": False
    }
    
    result = user_context_retriever_node(state)
    assert result["profile_found"] is False
    profile = result["user_profile"]
    assert profile["user_id"] == "USR_MISSING"
    assert profile["name"] is None
    assert profile["email"] is None
    assert profile["pan"] is None

def test_user_context_retriever_fallback_to_user_dict(monkeypatch, tmp_path):
    test_db = str(tmp_path / "node_test_fallback.db")
    monkeypatch.setenv("DUMMY_DB_TYPE", "sqlite")
    monkeypatch.setenv("DUMMY_SQLITE_PATH", test_db)
    
    # State has no direct 'user_id', but has 'user' dict with 'id'
    state = {
        "user": {"id": "USR002"},
        "session_id": 1,
        "history": [],
        "extracted": None,
        "vendors": None,
        "done": False
    }
    
    result = user_context_retriever_node(state)
    assert result["profile_found"] is True
    assert result["user_profile"]["user_id"] == "USR002"
    assert result["user_profile"]["name"] == "Priya Patel"

def test_user_context_retriever_missing_user_id(monkeypatch, tmp_path):
    # No user_id or user dict at all
    state = {
        "session_id": 1,
        "history": [],
        "extracted": None,
        "vendors": None,
        "done": False
    }
    
    result = user_context_retriever_node(state)
    assert result["profile_found"] is False
    profile = result["user_profile"]
    assert profile["user_id"] is None
    assert profile["name"] is None
