"""
Unit tests for Pydantic models in app.models and app.agents.state.

Tests cover:
- Model validation
- Field constraints
- Edge cases
"""

import pytest
from uuid import uuid4
from pydantic import ValidationError

from app.agents.state import GraphState, RankedCity
from app.models.brewery import FlavorDetail, FlavorProfile, Brewery


class TestRankedCity:
    """Tests for RankedCity model."""

    def test_create_valid_ranked_city(self, sample_ranked_city):
        """Test creating RankedCity with valid data."""
        city = RankedCity(**sample_ranked_city)

        assert city.city == "Philadelphia"
        assert city.state == "Pennsylvania"
        assert city.total_breweries == 23
        assert city.market_share == 0.45

    def test_market_share_validation_upper_bound(self):
        """Test that market_share cannot exceed 1.0."""
        with pytest.raises(ValidationError) as exc_info:
            RankedCity(
                city="Boston",
                state="MA",
                total_breweries=100,
                market_share=1.5  # Invalid: > 1.0
            )

        assert "market_share" in str(exc_info.value)

    def test_market_share_validation_lower_bound(self):
        """Test that market_share cannot be negative."""
        with pytest.raises(ValidationError) as exc_info:
            RankedCity(
                city="Boston",
                state="MA",
                total_breweries=10,
                market_share=-0.1  # Invalid: < 0.0
            )

        assert "market_share" in str(exc_info.value)

    def test_total_breweries_cannot_be_negative(self):
        """Test that total_breweries must be >= 0."""
        with pytest.raises(ValidationError) as exc_info:
            RankedCity(
                city="Boston",
                state="MA",
                total_breweries=-5,  # Invalid
                market_share=0.3
            )

        assert "total_breweries" in str(exc_info.value)

    def test_zero_market_share(self):
        """Test edge case of zero market share."""
        city = RankedCity(
            city="SmallTown",
            state="VT",
            total_breweries=0,
            market_share=0.0
        )

        assert city.total_breweries == 0
        assert city.market_share == 0.0


class TestGraphState:
    """Tests for GraphState model."""

    def test_create_minimal_graph_state(self):
        """Test creating GraphState with only required field."""
        state = GraphState(user_query="Test query")

        assert state.user_query == "Test query"
        assert state.ivy_cities == []
        assert state.ranked_cities == []
        assert state.analytics_metrics == {}
        assert state.filtered_breweries == []
        assert state.final_report == ""
        assert state.errors == []

    def test_create_full_graph_state(self, sample_graph_state_data):
        """Test creating GraphState with all fields."""
        state = GraphState(**sample_graph_state_data)

        assert state.user_query == "Cervejarias com perfil frutado"
        assert len(state.ivy_cities) == 2
        assert state.ivy_cities[0]["city"] == "Cambridge"

    def test_add_error_to_state(self):
        """Test appending errors to state."""
        state = GraphState(user_query="Test")
        state.errors.append("Agent 1 failed")
        state.errors.append("Agent 2 timeout")

        assert len(state.errors) == 2
        assert "Agent 1 failed" in state.errors

    def test_accumulate_data_through_pipeline(self):
        """Test state accumulation pattern used by agents."""
        # Initial state
        state = GraphState(user_query="Cervejarias IPA")

        # Agent 1: CitySearchAgent
        state.ivy_cities = [{"city": "Boston", "state": "MA"}]

        # Agent 2: BreweryAnalyticsAgent
        state.ranked_cities = [
            RankedCity(city="Boston", state="MA", total_breweries=10, market_share=1.0)
        ]
        state.analytics_metrics = {"total_cities": 1, "total_breweries": 10}

        # Agent 3: BreweryRetrievalAgent
        state.filtered_breweries = [{"name": "Test Brewery", "city": "Boston"}]

        # Agent 4: ReportGeneratorAgent
        state.final_report = "RELATÓRIO EXECUTIVO\n..."

        # Verify state accumulation
        assert len(state.ivy_cities) == 1
        assert len(state.ranked_cities) == 1
        assert len(state.filtered_breweries) == 1
        assert state.final_report.startswith("RELATÓRIO")


class TestFlavorDetail:
    """Tests for FlavorDetail model."""

    def test_create_flavor_detail_minimal(self):
        """Test creating FlavorDetail with minimal data."""
        flavor = FlavorDetail(present=False)

        assert flavor.present is False
        assert flavor.intensity is None
        assert flavor.subtypes is None
        assert flavor.evidence == []

    def test_create_flavor_detail_full(self, sample_flavor_detail):
        """Test creating FlavorDetail with all fields."""
        flavor = FlavorDetail(**sample_flavor_detail)

        assert flavor.present is True
        assert flavor.intensity == "primary"
        assert "citrus" in flavor.subtypes
        assert len(flavor.evidence) == 1

    def test_intensity_literal_validation(self):
        """Test that intensity only accepts valid values."""
        # Valid values
        for intensity in ["primary", "secondary", "subtle"]:
            flavor = FlavorDetail(present=True, intensity=intensity)
            assert flavor.intensity == intensity

        # Invalid value
        with pytest.raises(ValidationError):
            FlavorDetail(present=True, intensity="invalid")


class TestBrewery:
    """Tests for Brewery model."""

    def test_create_brewery_minimal(self):
        """Test creating Brewery with minimal required fields."""
        brewery_id = uuid4()
        brewery = Brewery(
            id=brewery_id,
            name="Minimal Brewery",
            brewery_type="micro",
            portfolio_summary="Craft beers",
            portfolio_description="Focus on IPAs and stouts",
            flavor_profile=FlavorProfile(
                fruit_forward=FlavorDetail(present=False),
                hop_forward=FlavorDetail(present=True, intensity="primary"),
                malt_forward=FlavorDetail(present=False),
                sour_or_tart=FlavorDetail(present=False),
                roasted_or_smoky=FlavorDetail(present=False),
                spiced_or_herbal=FlavorDetail(present=False),
                sweet_or_dessert_like=FlavorDetail(present=False),
                barrel_aged_or_wood_influenced=FlavorDetail(present=False)
            )
        )

        assert brewery.id == brewery_id
        assert brewery.name == "Minimal Brewery"
        assert brewery.brewery_type == "micro"
        assert brewery.flavor_profile.hop_forward.present is True

    def test_brewery_type_literal_validation(self):
        """Test that brewery_type only accepts valid types."""
        brewery_id = uuid4()

        # Valid brewery types
        valid_types = ["micro", "nano", "regional", "brewpub", "large"]
        for btype in valid_types:
            brewery = Brewery(
                id=brewery_id,
                name="Test",
                brewery_type=btype,
                portfolio_summary="Test",
                portfolio_description="Test",
                flavor_profile=FlavorProfile(
                    fruit_forward=FlavorDetail(present=False),
                    hop_forward=FlavorDetail(present=False),
                    malt_forward=FlavorDetail(present=False),
                    sour_or_tart=FlavorDetail(present=False),
                    roasted_or_smoky=FlavorDetail(present=False),
                    spiced_or_herbal=FlavorDetail(present=False),
                    sweet_or_dessert_like=FlavorDetail(present=False),
                    barrel_aged_or_wood_influenced=FlavorDetail(present=False)
                )
            )
            assert brewery.brewery_type == btype
