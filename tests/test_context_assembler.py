"""
tests/test_context_assembler.py — Unit tests for ContextAssembler node.
"""
from nodes.context_assembler import context_assembler_node

def test_context_assembler_full_success():
    # Arrange
    state = {
        "user_profile": {
            "name": "Jane Doe",
            "email": "jane@example.com",
            "phone": "+919999988888",
            "pan": "ABCDE1234F"
        },
        "validated_address": {
            "address": "456 Park Avenue",
            "city": "Bengaluru",
            "state": "Karnataka",
            "country": "India",
            "pincode": "560001"
        },
        "location_data": {
            "latitude": 12.9716,
            "longitude": 77.5946
        },
        "time_data": "2026-06-03T16:15:00Z"
    }

    # Act
    output = context_assembler_node(state)

    # Assert
    assert "context" in output
    ctx = output["context"]
    assert ctx["name"] == "Jane Doe"
    assert ctx["email"] == "jane@example.com"
    assert ctx["phone"] == "+919999988888"
    assert ctx["pan"] == "ABCDE1234F"
    assert ctx["address"] == "456 Park Avenue"
    assert ctx["city"] == "Bengaluru"
    assert ctx["state"] == "Karnataka"
    assert ctx["country"] == "India"
    assert ctx["pincode"] == "560001"
    assert ctx["latitude"] == 12.9716
    assert ctx["longitude"] == 77.5946
    assert ctx["current_time"] == "2026-06-03T16:15:00Z"


def test_context_assembler_normalization_and_null_removal():
    # Arrange: Values with spaces, empty strings, and None values
    state = {
        "user_profile": {
            "name": "  Alice Smith  ",
            "email": " alice.smith@example.com ",
            "phone": "   ",  # will be filtered out
            "pan": None       # will be filtered out
        },
        "address_validation": {
            "street": " 12 Pine St ",
            "city": "  Pune  ",
            "state": "Maharashtra",
            "country": ""  # empty string, will be filtered out
        },
        "user_location": {
            "latitude": 18.5204,
            "longitude": 73.8567,
            "country": "India"  # fallback country
        },
        "current_time": " 2026-06-03T16:15:00Z "
    }

    # Act
    output = context_assembler_node(state)

    # Assert
    assert "context" in output
    ctx = output["context"]
    assert ctx["name"] == "Alice Smith"
    assert ctx["email"] == "alice.smith@example.com"
    assert "phone" not in ctx
    assert "pan" not in ctx
    assert ctx["address"] == "12 Pine St"
    assert ctx["city"] == "Pune"
    assert ctx["country"] == "India"  # extracted as fallback from location
    assert ctx["latitude"] == 18.5204
    assert ctx["current_time"] == "2026-06-03T16:15:00Z"


def test_context_assembler_empty_state():
    # Arrange
    state = {}

    # Act
    output = context_assembler_node(state)

    # Assert
    assert "context" in output
    assert output["context"] == {}
