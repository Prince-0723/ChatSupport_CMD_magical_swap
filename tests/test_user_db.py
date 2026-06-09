"""
tests/test_user_db.py — Unit tests for the Dummy User Database module.
"""
import os
import json
import pytest
import sqlite3
from user_db.models import User
from user_db.exceptions import UserNotFoundError, DatabaseConnectionError
from user_db.repository.json_repo import JSONUserRepository
from user_db.repository.sqlite_repo import SQLiteUserRepository
from user_db.service.user_service import UserService
from user_db import get_user_repository, get_user_service

# Path to the actual sample JSON file to use in tests or setup a mock one
@pytest.fixture
def sample_json_file(tmp_path):
    data = [
        {
            "user_id": "USR001",
            "name": "Rahul Sharma",
            "email": "rahul.sharma@example.com",
            "phone": "+919876543210",
            "address": "Flat 402, Shanti Vihar, Sector 15",
            "city": "Mumbai",
            "state": "Maharashtra",
            "country": "India",
            "pincode": "400001",
            "pan": "ABCDE1234F",
            "created_at": "2026-01-15T10:30:00Z"
        },
        {
            "user_id": "USR002",
            "name": "Priya Patel",
            "email": "priya.patel@example.com",
            "phone": "+919812345678",
            "address": "12, Gokul Dham, SG Highway",
            "city": "Ahmedabad",
            "state": "Gujarat",
            "country": "India",
            "pincode": "380015",
            "pan": "FGHIJ5678K",
            "created_at": "2026-01-20T11:45:00Z"
        }
    ]
    file_path = tmp_path / "test_users.json"
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f)
    return str(file_path)

@pytest.fixture
def sqlite_db_path(tmp_path):
    return str(tmp_path / "test_dummy_user.db")


# ── Model Tests ────────────────────────────────────────────────────────────────

def test_user_model():
    user_dict = {
        "user_id": "USR001",
        "name": "Rahul Sharma",
        "email": "rahul.sharma@example.com",
        "phone": "+919876543210",
        "address": "Flat 402, Shanti Vihar, Sector 15",
        "city": "Mumbai",
        "state": "Maharashtra",
        "country": "India",
        "pincode": "400001",
        "pan": "ABCDE1234F",
        "created_at": "2026-01-15T10:30:00Z"
    }
    user = User.from_dict(user_dict)
    assert user.user_id == "USR001"
    assert user.name == "Rahul Sharma"
    assert user.to_dict() == user_dict


# ── JSON Repository Tests ──────────────────────────────────────────────────────

def test_json_repo_get_by_id(sample_json_file):
    repo = JSONUserRepository(sample_json_file)
    
    # Existing user
    user = repo.get_user_by_id("USR001")
    assert user is not None
    assert user.name == "Rahul Sharma"
    
    # Non-existing user
    user = repo.get_user_by_id("INVALID")
    assert user is None

def test_json_repo_get_by_email(sample_json_file):
    repo = JSONUserRepository(sample_json_file)
    
    # Existing user (case insensitivity & whitespace check)
    user = repo.get_user_by_email(" PRIYA.patel@example.com ")
    assert user is not None
    assert user.user_id == "USR002"
    
    # Non-existing email
    user = repo.get_user_by_email("unknown@example.com")
    assert user is None

def test_json_repo_search(sample_json_file):
    repo = JSONUserRepository(sample_json_file)
    
    # Search by city
    results = repo.search_user("Mumbai")
    assert len(results) == 1
    assert results[0].user_id == "USR001"
    
    # Search by partial name
    results = repo.search_user("patel")
    assert len(results) == 1
    assert results[0].user_id == "USR002"
    
    # Search no match
    results = repo.search_user("Delhi")
    assert len(results) == 0


# ── SQLite Repository Tests ────────────────────────────────────────────────────

def test_sqlite_repo_init_and_seed(sqlite_db_path):
    # SQLite repository should create table and seed if empty.
    repo = SQLiteUserRepository(sqlite_db_path)
    
    # Check if table exists
    with repo._get_conn() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='dummy_users'")
        row = cursor.fetchone()
        assert row is not None
        
        # There should be seeded users in test because it reads sample_users.json
        cursor.execute("SELECT COUNT(*) FROM dummy_users")
        count = cursor.fetchone()[0]
        assert count >= 20

def test_sqlite_repo_queries(sqlite_db_path):
    repo = SQLiteUserRepository(sqlite_db_path)
    
    # Get by ID
    user = repo.get_user_by_id("USR001")
    assert user is not None
    assert user.name == "Rahul Sharma"
    
    # Get by Email (case insensitive)
    user = repo.get_user_by_email("  RAHUL.sharma@example.com  ")
    assert user is not None
    assert user.user_id == "USR001"
    
    # Search
    results = repo.search_user("Maharashtra")
    # There could be multiple Maharashtra users among the 20 sample users
    assert len(results) >= 1
    assert any(u.user_id == "USR001" for u in results)


# ── Service Layer Tests ────────────────────────────────────────────────────────

def test_service_fetch_profile(sample_json_file):
    repo = JSONUserRepository(sample_json_file)
    service = UserService(repo)
    
    # Success profile fetch
    res = service.fetch_user_profile("USR001")
    assert res["success"] is True
    assert res["data"]["name"] == "Rahul Sharma"
    
    # Failure profile fetch
    res = service.fetch_user_profile("INVALID_ID")
    assert res["success"] is False
    assert "User not found" in res["message"]

def test_service_validate_exists(sample_json_file):
    repo = JSONUserRepository(sample_json_file)
    service = UserService(repo)
    
    # Validate by ID success
    res = service.validate_user_exists(user_id="USR001")
    assert res["success"] is True
    assert res["data"]["exists"] is True
    assert res["data"]["user_id"] == "USR001"
    
    # Validate by Email success
    res = service.validate_user_exists(email="priya.patel@example.com")
    assert res["success"] is True
    assert res["data"]["exists"] is True
    assert res["data"]["user_id"] == "USR002"
    
    # Validate failure (user not found)
    res = service.validate_user_exists(user_id="UNKNOWN")
    assert res["success"] is False
    assert res["message"] == "User not found"
    
    # Validate failure (no input)
    res = service.validate_user_exists()
    assert res["success"] is False
    assert "Either user_id or email must be provided" in res["message"]


# ── Factory Swap Tests ─────────────────────────────────────────────────────────

def test_factory_selection(monkeypatch, tmp_path):
    # Test JSON config
    monkeypatch.setenv("DUMMY_DB_TYPE", "json")
    repo = get_user_repository()
    assert isinstance(repo, JSONUserRepository)
    
    # Test SQLite config
    monkeypatch.setenv("DUMMY_DB_TYPE", "sqlite")
    test_db = str(tmp_path / "factory_test.db")
    monkeypatch.setenv("DUMMY_SQLITE_PATH", test_db)
    
    repo2 = get_user_repository()
    assert isinstance(repo2, SQLiteUserRepository)
    
    service = get_user_service("sqlite")
    assert isinstance(service.repository, SQLiteUserRepository)
