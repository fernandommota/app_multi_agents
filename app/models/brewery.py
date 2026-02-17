from typing import Optional, List, Literal
from pydantic import BaseModel, Field
from uuid import UUID

class BreweryInputDataModel(BaseModel):
    """Input model for brewery data from Open Brewery DB."""
    id: UUID
    name: str
    brewery_type: str
    address_1: Optional[str] = None
    address_2: Optional[str] = None
    address_3: Optional[str] = None
    city: Optional[str] = None
    state_province: Optional[str] = None
    postal_code: Optional[str] = None
    country: Optional[str] = None
    longitude: Optional[float] = None
    latitude: Optional[float] = None
    phone: Optional[str] = None
    website_url: Optional[str] = None
    state: Optional[str] = None
    street: Optional[str] = None

class FlavorDetail(BaseModel):
    """
    Detail for a specific flavor category.

    Attributes:
        present: Whether this flavor is present
        intensity: Intensity level (primary, secondary, subtle, or None)
        subtypes: Optional list of flavor subtypes
        evidence: Text excerpts supporting this flavor classification
    """
    present: bool = Field(
        description="Whether this flavor profile is present in the brewery's portfolio"
    )
    intensity: Optional[Literal["primary", "secondary", "subtle"]] = Field(
        default=None,
        description="Intensity level of the flavor profile"
    )
    subtypes: Optional[List[str]] = Field(
        default=None,
        description="Specific subtypes of this flavor (e.g., citrus, tropical for fruit_forward)"
    )
    evidence: List[str] = Field(
        default_factory=list,
        description="Text excerpts from source material supporting this classification"
    )


class FlavorProfile(BaseModel):
    """
    Complete flavor profile for a brewery's portfolio.

    Categorizes the brewery's beers across multiple flavor dimensions
    based on portfolio analysis from Ollama.
    """
    fruit_forward: FlavorDetail = Field(
        description="Fruit-forward characteristics (citrus, tropical, berry, etc.)"
    )
    hop_forward: FlavorDetail = Field(
        description="Hop-forward characteristics (bitter, floral, piney, etc.)"
    )
    malt_forward: FlavorDetail = Field(
        description="Malt-forward characteristics (caramel, toffee, bread, etc.)"
    )
    sour_or_tart: FlavorDetail = Field(
        description="Sour or tart characteristics (acidic, funky, wild, etc.)"
    )
    roasted_or_smoky: FlavorDetail = Field(
        description="Roasted or smoky characteristics (coffee, chocolate, ash, etc.)"
    )
    spiced_or_herbal: FlavorDetail = Field(
        description="Spiced or herbal characteristics (pepper, herbs, botanical, etc.)"
    )
    sweet_or_dessert_like: FlavorDetail = Field(
        description="Sweet or dessert-like characteristics (vanilla, pastry, candy, etc.)"
    )
    barrel_aged_or_wood_influenced: FlavorDetail = Field(
        description="Barrel-aged or wood-influenced characteristics (oak, bourbon, wine, etc.)"
    )


class Brewery(BaseModel):
    """
    Complete brewery model with portfolio analysis from Ollama.

    Attributes:
        id: Unique identifier for the brewery
        name: Brewery name
        brewery_type: Type of brewery (micro, large, brewpub, etc.)
        city: City where the brewery is located
        state: State where the brewery is located
        state_province: State/province where the brewery is located
        country: Country where the brewery is located
        address_1: Primary address line
        address_2: Secondary address line
        address_3: Tertiary address line
        street: Street address
        postal_code: Postal/ZIP code
        latitude: Geographic latitude coordinate
        longitude: Geographic longitude coordinate
        phone: Contact phone number
        website_url: Brewery website URL
        portfolio_summary: Brief summary of the brewery's portfolio
        portfolio_description: Detailed description of the brewery's portfolio
        beer_styles: List of beer styles produced
        flavor_profile: Detailed flavor profile analysis
    """
    id: UUID = Field(
        description="Unique identifier for the brewery"
    )
    name: str = Field(
        description="Official brewery name"
    )
    brewery_type: Literal[
        "micro",
        "nano",
        "regional",
        "large",
        "planning",
        "bar",
        "contract",
        "proprietor",
        "brewpub",
        "closed"
    ] = Field(
        description="Classification of brewery type"
    )
    city: Optional[str] = Field(
        default=None,
        description="City where the brewery is located"
    )
    state: Optional[str] = Field(
        default=None,
        description="State where the brewery is located"
    )
    state_province: Optional[str] = Field(
        default=None,
        description="State/province where the brewery is located (alternative field)"
    )
    country: Optional[str] = Field(
        default=None,
        description="Country where the brewery is located"
    )
    address_1: Optional[str] = Field(
        default=None,
        description="Primary address line"
    )
    address_2: Optional[str] = Field(
        default=None,
        description="Secondary address line"
    )
    address_3: Optional[str] = Field(
        default=None,
        description="Tertiary address line"
    )
    street: Optional[str] = Field(
        default=None,
        description="Street address"
    )
    postal_code: Optional[str] = Field(
        default=None,
        description="Postal/ZIP code"
    )
    latitude: Optional[float] = Field(
        default=None,
        description="Geographic latitude coordinate"
    )
    longitude: Optional[float] = Field(
        default=None,
        description="Geographic longitude coordinate"
    )
    phone: Optional[str] = Field(
        default=None,
        description="Contact phone number"
    )
    website_url: Optional[str] = Field(
        default=None,
        description="Brewery website URL"
    )
    portfolio_summary: str = Field(
        description="Concise factual summary of the brewery's portfolio from Ollama analysis"
    )
    portfolio_description: str = Field(
        description="Detailed description of the brewery's portfolio and offerings from Ollama analysis"
    )
    beer_styles: List[str] = Field(
        default_factory=list,
        description="List of beer styles produced by this brewery"
    )
    flavor_profile: FlavorProfile = Field(
        description="Comprehensive flavor profile analysis from Ollama"
    )
    