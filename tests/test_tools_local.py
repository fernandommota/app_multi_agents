"""
Unit tests for SearchLocalTool.

Tests cover:
- Loading Ivy League universities from JSON
- Extracting unique cities
- Data caching behavior
"""

import pytest
import os

from app.tools.search_local import SearchLocalTool


class TestSearchLocalTool:
    """Tests for SearchLocalTool."""

    def test_load_universities(self):
        """Test loading all Ivy League universities."""
        tool = SearchLocalTool()
        universities = tool.get_all_universities()

        # Should return 8 Ivy League universities
        assert len(universities) == 8

        # Verify structure of first university
        first = universities[0]
        assert "name" in first
        assert "city" in first
        assert "state" in first
        assert "founded" in first
        assert "student_population" in first

    def test_get_ivy_league_cities(self):
        """Test extracting unique city names."""
        tool = SearchLocalTool()
        cities = tool.get_ivy_league_cities()

        # Should return 8 unique cities (sorted alphabetically)
        assert len(cities) == 8

        # Verify some known cities
        assert "Cambridge" in cities
        assert "New Haven" in cities
        assert "Philadelphia" in cities
        assert "Princeton" in cities

        # Verify alphabetical sorting
        assert cities == sorted(cities)

    def test_cities_are_unique(self):
        """Test that cities list has no duplicates."""
        tool = SearchLocalTool()
        cities = tool.get_ivy_league_cities()

        # Convert to set and back - length should be same
        assert len(cities) == len(set(cities))

    def test_data_caching(self):
        """Test that data is loaded once and cached."""
        tool = SearchLocalTool()

        # First call loads data
        universities1 = tool.get_all_universities()

        # Second call should return cached data
        universities2 = tool.get_all_universities()

        # Should be the same object (cached)
        assert universities1 is universities2

    def test_university_has_required_fields(self):
        """Test that each university has required fields."""
        tool = SearchLocalTool()
        universities = tool.get_all_universities()

        required_fields = ["name", "city", "state", "country", "founded"]

        for university in universities:
            for field in required_fields:
                assert field in university
                assert university[field] is not None

    def test_specific_university_data(self):
        """Test data for a specific known university."""
        tool = SearchLocalTool()
        universities = tool.get_all_universities()

        # Find Harvard
        harvard = next(
            (u for u in universities if u["name"] == "Harvard University"),
            None
        )

        assert harvard is not None
        assert harvard["city"] == "Cambridge"
        assert harvard["state"] == "Massachusetts"
        assert harvard["founded"] == 1636

    def test_data_file_exists(self):
        """Test that the JSON data file exists at expected path."""
        tool = SearchLocalTool()

        assert os.path.exists(tool.data_file)
        assert tool.data_file.endswith("ivy_league_universities.json")
