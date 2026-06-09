"""
tests/test_structured_json_builder.py — Unit tests for the StructuredJsonBuilder node.
"""
import pytest
from pydantic import ValidationError
from nodes.structured_json_builder import (
    structured_json_builder_node,
    UserProfileDetailModel,
    StructuredJsonOutput
)

def test_structured_json_builder_success():
    # Arrange: Profile, validated address, and collected info completely populated and valid
    state = {
        "user_profile": {
            "name": "John Doe",
            "email": "john.doe@example.com"
        },
        "validated_address": {
            "address": "123 Main St",
            "city": "Bengaluru",
            "state": "Karnataka",
            "country": "India"
        },
        "collected_user_information": {}
    }

    # Act
    output = structured_json_builder_node(state)

    # Assert
    assert "user" in output
    user_data = output["user"]
    assert user_data["name"] == "John Doe"
    assert user_data["email"] == "john.doe@example.com"
    assert user_data["address"] == "123 Main St"
    assert user_data["city"] == "Bengaluru"
    assert user_data["state"] == "Karnataka"
    assert user_data["country"] == "India"


def test_structured_json_builder_fallbacks():
    # Arrange: Distribute information across all different dicts in the state
    state = {
        "user_profile": {
            "name": "Jane Smith"
        },
        "address_validation": {
            "street": "456 Oak Ave",
            "city": "Mumbai"
        },
        "collected_user_information": {
            "email": "jane.smith@example.org",
            "state": "Maharashtra",
            "country": "India"
        }
    }

    # Act
    output = structured_json_builder_node(state)

    # Assert
    assert "user" in output
    user_data = output["user"]
    assert user_data["name"] == "Jane Smith"
    assert user_data["email"] == "jane.smith@example.org"
    assert user_data["address"] == "456 Oak Ave"
    assert user_data["city"] == "Mumbai"
    assert user_data["state"] == "Maharashtra"
    assert user_data["country"] == "India"


def test_structured_json_builder_whitespace_stripping():
    # Arrange: Values with leading/trailing whitespaces
    state = {
        "user_profile": {
            "name": "  Alice Johnson  ",
            "email": "  alice.j@example.com \n",
            "address": "\t789 Pine Road ",
            "city": " Chennai  ",
            "state": "Tamil Nadu",
            "country": "India"
        }
    }

    # Act
    output = structured_json_builder_node(state)

    # Assert
    user_data = output["user"]
    assert user_data["name"] == "Alice Johnson"
    assert user_data["email"] == "alice.j@example.com"
    assert user_data["address"] == "789 Pine Road"
    assert user_data["city"] == "Chennai"


def test_structured_json_builder_missing_field():
    # Arrange: Missing "country"
    state = {
        "user_profile": {
            "name": "Bob Williams",
            "email": "bob@example.com",
            "address": "321 Elm St",
            "city": "Delhi",
            "state": "Delhi"
            # country is missing!
        }
    }

    # Act & Assert
    with pytest.raises(ValidationError) as exc_info:
        structured_json_builder_node(state)
    
    assert "country" in str(exc_info.value)


def test_structured_json_builder_empty_field():
    # Arrange: Empty string for city
    state = {
        "user_profile": {
            "name": "Bob Williams",
            "email": "bob@example.com",
            "address": "321 Elm St",
            "city": "   ",  # will be stripped to empty string, causing validation error
            "state": "Delhi",
            "country": "India"
        }
    }

    # Act & Assert
    with pytest.raises(ValidationError) as exc_info:
        structured_json_builder_node(state)
    
    assert "city" in str(exc_info.value)


def test_structured_json_builder_invalid_email():
    # Arrange: Invalid email string
    state = {
        "user_profile": {
            "name": "Bob Williams",
            "email": "bob_at_example_dot_com",
            "address": "321 Elm St",
            "city": "Delhi",
            "state": "Delhi",
            "country": "India"
        }
    }

    # Act & Assert
    with pytest.raises(ValidationError) as exc_info:
        structured_json_builder_node(state)
    
    assert "email" in str(exc_info.value)
    assert "Invalid email address format" in str(exc_info.value)
