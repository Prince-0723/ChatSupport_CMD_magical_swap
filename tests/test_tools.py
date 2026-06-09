"""
tests/test_tools.py — Unit tests for the tools and their LangGraph wrappers.
"""
import datetime
from nodes.tools import (
    get_current_time_tool,
    get_user_location_tool,
    geocode_address_tool,
    current_time_node,
    user_location_node,
    address_geocoding_node
)

def test_current_time_tool():
    # Act
    res = get_current_time_tool.invoke({})
    
    # Assert
    assert isinstance(res, str)
    # Check that we can parse it as ISO format
    dt = datetime.datetime.fromisoformat(res)
    assert dt is not None


def test_user_location_tool():
    # Act & Assert
    res1 = get_user_location_tool.invoke({"user_id": "USR001"})
    assert res1["city"] == "Mumbai"
    assert res1["latitude"] == 19.0760
    
    res2 = get_user_location_tool.invoke({"user_id": "USR002"})
    assert res2["city"] == "Bengaluru"
    assert res2["longitude"] == 77.5946

    # Test default fallback
    res_default = get_user_location_tool.invoke({"user_id": "UNKNOWN"})
    assert res_default["city"] == "Delhi"
    assert "latitude" in res_default


def test_geocode_address_tool():
    # Act
    res = geocode_address_tool.invoke({
        "address": "100 Outer Ring Road",
        "city": "Bengaluru",
        "state": "Karnataka",
        "country": "India"
    })
    
    # Assert
    assert "latitude" in res
    assert "longitude" in res
    assert "100 Outer Ring Road" in res["formatted_address"]
    
    # Verify determinism: calling it again with same parameters returns same coordinates
    res2 = geocode_address_tool.invoke({
        "address": "100 Outer Ring Road",
        "city": "Bengaluru",
        "state": "Karnataka",
        "country": "India"
    })
    assert res["latitude"] == res2["latitude"]
    assert res["longitude"] == res2["longitude"]


def test_current_time_node():
    # Arrange
    state = {}
    
    # Act
    update = current_time_node(state)
    
    # Assert
    assert "current_time" in update
    assert isinstance(update["current_time"], str)


def test_user_location_node():
    # Arrange: scenario 1: user_id is flat key
    state1 = {"user_id": "USR001"}
    # Act
    update1 = user_location_node(state1)
    # Assert
    assert update1["user_location"]["city"] == "Mumbai"

    # Arrange: scenario 2: user_id is in state['user'] dict
    state2 = {"user": {"id": "USR002"}}
    # Act
    update2 = user_location_node(state2)
    # Assert
    assert update2["user_location"]["city"] == "Bengaluru"

    # Arrange: scenario 3: fallback
    state3 = {}
    # Act
    update3 = user_location_node(state3)
    # Assert
    assert update3["user_location"]["city"] == "Delhi"


def test_address_geocoding_node():
    # Arrange: fields spread across user_profile
    state = {
        "user_profile": {
            "address": "Brigade Road",
            "city": "Bengaluru",
            "state": "Karnataka",
            "country": "India"
        }
    }
    
    # Act
    update = address_geocoding_node(state)
    
    # Assert
    assert "geocoded_location" in update
    assert "latitude" in update["geocoded_location"]
    assert "longitude" in update["geocoded_location"]
    assert "Brigade Road" in update["geocoded_location"]["formatted_address"]
