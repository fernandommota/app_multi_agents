"""
Pytest configuration and shared fixtures for unit tests.

This module provides reusable fixtures across all test modules.
"""

import pytest
from uuid import uuid4


@pytest.fixture
def sample_brewery_data():
    """Sample brewery data from Open Brewery DB API format."""
    return {
        "id": str(uuid4()),
        "name": "Test Brewery",
        "brewery_type": "micro",
        "city": "Cambridge",
        "state": "Massachusetts",
        "state_province": "Massachusetts",
        "country": "United States",
        "address_1": "123 Beer St",
        "postal_code": "02138",
        "latitude": 42.3736,
        "longitude": -71.1097,
        "phone": "555-1234",
        "website_url": "https://testbrewery.com"
    }


@pytest.fixture
def sample_flavor_detail():
    """Sample FlavorDetail data."""
    return {
        "present": True,
        "intensity": "primary",
        "subtypes": ["citrus", "tropical"],
        "evidence": ["Found citrus notes in IPA lineup"]
    }


@pytest.fixture
def sample_ranked_city():
    """Sample RankedCity data."""
    return {
        "city": "Philadelphia",
        "state": "Pennsylvania",
        "total_breweries": 23,
        "market_share": 0.45
    }


@pytest.fixture
def sample_graph_state_data():
    """Sample GraphState initialization data."""
    return {
        "user_query": "Cervejarias com perfil frutado",
        "ivy_cities": [
            {"city": "Cambridge", "state": "Massachusetts"},
            {"city": "New Haven", "state": "Connecticut"}
        ],
        "ranked_cities": [],
        "analytics_metrics": {},
        "filtered_breweries": [],
        "final_report": "",
        "errors": []
    }
