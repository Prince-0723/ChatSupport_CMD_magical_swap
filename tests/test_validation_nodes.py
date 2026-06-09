"""
tests/test_validation_nodes.py — Unit tests for address validator and missing information detector.
"""
import pytest
from utils.address_validation import validate_address_completeness, validate_geo_location
from nodes.address_validator import address_validator_node
from nodes.missing_info_detector import missing_information_detector_node

# ── Utility Tests ─────────────────────────────────────────────────────────────

def test_validate_address_completeness_success():
    addr = {
        "address": "Flat 402, Shanti Vihar",
        "city": "Mumbai",
        "state": "Maharashtra",
        "country": "India",
        "pincode": "400001"
    }
    res = validate_address_completeness(addr)
    assert res["address_valid"] is True
    assert len(res["missing_fields"]) == 0

def test_validate_address_completeness_missing_fields():
    addr = {
        "address": "Flat 402, Shanti Vihar",
        "state": "Maharashtra",
        "country": "India"
    }
    res = validate_address_completeness(addr)
    assert res["address_valid"] is False
    assert "city" in res["missing_fields"]
    assert "pincode" in res["missing_fields"]
    assert "street" not in res["missing_fields"]

def test_validate_address_completeness_missing_street():
    addr = {
        "city": "Mumbai",
        "state": "Maharashtra",
        "country": "India",
        "pincode": "400001"
    }
    res = validate_address_completeness(addr)
    assert res["address_valid"] is False
    assert "street" in res["missing_fields"]

def test_validate_geo_location():
    res = validate_geo_location({})
    assert res["geo_valid"] is True
    assert "coordinates" in res
    assert "latitude" in res["coordinates"]


# ── AddressValidator Node Tests ────────────────────────────────────────────────

def test_address_validator_node_success():
    state = {
        "user_profile": {
            "address": "123 Main St",
            "city": "Bengaluru",
            "state": "Karnataka",
            "country": "India",
            "pincode": "560103"
        }
    }
    res = address_validator_node(state)
    assert res["address_valid"] is True
    assert len(res["missing_fields"]) == 0
    assert res["address_validation"]["address_valid"] is True

def test_address_validator_node_missing():
    state = {
        "user_profile": {
            "address": "123 Main St",
            "state": "Karnataka",
            "country": "India"
        }
    }
    res = address_validator_node(state)
    assert res["address_valid"] is False
    assert "city" in res["missing_fields"]
    assert "pincode" in res["missing_fields"]
    assert res["address_validation"]["address_valid"] is False

def test_address_validator_node_fallback():
    # Node should fall back to state["user"] if state["user_profile"] is empty
    state = {
        "user": {
            "address": "123 Main St",
            "city": "Bengaluru",
            "state": "Karnataka",
            "country": "India",
            "pincode": "560103"
        }
    }
    res = address_validator_node(state)
    assert res["address_valid"] is True
    assert len(res["missing_fields"]) == 0
    assert res["address_validation"]["address_valid"] is True

def test_address_validator_node_empty():
    state = {}
    res = address_validator_node(state)
    assert res["address_valid"] is False
    assert "street" in res["missing_fields"]
    assert "city" in res["missing_fields"]


# ── MissingInformationDetector Node Tests ──────────────────────────────────────

def test_missing_info_detector_success():
    state = {
        "user_profile": {
            "name": "Rahul Sharma",
            "email": "rahul@example.com",
            "address": "Flat 402, Shanti Vihar",
            "city": "Mumbai",
            "state": "Maharashtra",
            "country": "India"
        },
        "address_validation": {
            "address_valid": True,
            "missing_fields": []
        }
    }
    res = missing_information_detector_node(state)
    assert res["missing_information"] is False
    assert "missing_fields" not in res

def test_missing_info_detector_missing_from_validation():
    # address_validation reports city missing, detector should catch it
    state = {
        "user_profile": {
            "name": "Rahul Sharma",
            "email": "rahul@example.com",
            "address": "Flat 402, Shanti Vihar",
            "city": "Mumbai",
            "state": "Maharashtra",
            "country": "India"
        },
        "address_validation": {
            "address_valid": False,
            "missing_fields": ["city"]
        }
    }
    res = missing_information_detector_node(state)
    assert res["missing_information"] is True
    assert "city" in res["missing_fields"]

def test_missing_info_detector_missing_fields():
    state = {
        "user_profile": {
            "name": "",
            "email": "rahul@example.com",
            "address": "Flat 402, Shanti Vihar",
            "state": "Maharashtra",
            "country": "India"
        },
        "address_validation": {
            "address_valid": False,
            "missing_fields": ["city", "pincode"]
        }
    }
    res = missing_information_detector_node(state)
    assert res["missing_information"] is True
    assert "name" in res["missing_fields"]
    assert "city" in res["missing_fields"]
    assert "email" not in res["missing_fields"]

def test_missing_info_detector_fallback():
    state = {
        "user": {
            "name": "Rahul Sharma",
            "email": "rahul@example.com",
            "address": "Flat 402, Shanti Vihar",
            "city": "Mumbai",
            "state": "Maharashtra",
            "country": "India"
        }
    }
    res = missing_information_detector_node(state)
    assert res["missing_information"] is False

def test_missing_info_detector_empty():
    state = {}
    res = missing_information_detector_node(state)
    assert res["missing_information"] is True
    assert len(res["missing_fields"]) == 6
