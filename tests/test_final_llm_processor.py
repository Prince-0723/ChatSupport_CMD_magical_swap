"""
tests/test_final_llm_processor.py — Unit tests for FinalLLMProcessor node and routing logic.
"""
from unittest.mock import MagicMock, patch
import pytest
from nodes.final_llm_processor import (
    final_llm_processor_node,
    route_after_final_llm
)

def test_final_llm_processor_missing_fields():
    # Arrange: Missing "country"
    state = {
        "context": {
            "name": "John Doe",
            "email": "john@example.com",
            "address": "123 Main St",
            "city": "Bengaluru",
            "state": "Karnataka"
            # country is missing!
        },
        "history": [{"role": "user", "content": "Book a plumber"}]
    }

    # Act
    output = final_llm_processor_node(state)

    # Assert
    assert output["llm_called"] is False
    assert output["requires_user_input"] is True


def test_final_llm_processor_routing():
    # Arrange: Missing fields state
    state_missing = {
        "context": {
            "name": "John Doe"
        }
    }
    # Act & Assert
    assert route_after_final_llm(state_missing) == "collect"

    # Arrange: Complete fields state
    state_complete = {
        "context": {
            "name": "John Doe",
            "email": "john@example.com",
            "address": "123 Main St",
            "city": "Bengaluru",
            "state": "Karnataka",
            "country": "India"
        }
    }
    # Act & Assert
    assert route_after_final_llm(state_complete) == "end"


@patch("nodes.final_llm_processor.OpenAI")
def test_final_llm_processor_success(mock_openai_class):
    # Arrange: Mock OpenAI client response
    mock_client = MagicMock()
    mock_openai_class.return_value = mock_client
    
    mock_response = MagicMock()
    mock_choice = MagicMock()
    mock_choice.message.content = "Sure, I can book that for you."
    mock_response.choices = [mock_choice]
    mock_client.chat.completions.create.return_value = mock_response

    state = {
        "context": {
            "name": "John Doe",
            "email": "john@example.com",
            "address": "123 Main St",
            "city": "Bengaluru",
            "state": "Karnataka",
            "country": "India"
        },
        "history": [{"role": "user", "content": "Book a plumber"}]
    }

    # Act
    output = final_llm_processor_node(state)

    # Assert
    assert output["llm_called"] is True
    assert output["llm_response"] == "Sure, I can book that for you."
    assert len(output["history"]) == 2
    assert output["history"][-1]["role"] == "assistant"
    assert output["history"][-1]["content"] == "Sure, I can book that for you."
    
    # Verify OpenAI chat completions was called with expected prompt/system role
    mock_client.chat.completions.create.assert_called_once()
    called_args = mock_client.chat.completions.create.call_args[1]
    assert called_args["model"] == "gpt-4o-mini"
    assert called_args["messages"][0]["role"] == "system"
    assert "John Doe" in called_args["messages"][0]["content"]
    assert "Book a plumber" in called_args["messages"][0]["content"]
