import requests
from typing import List, Dict, Optional
from app.services.log import get_logger

logger = get_logger(__name__)


class SearchAPITool:
    """Open Brewery DB API wrapper for searching breweries"""

    BASE_URL = "https://api.openbrewerydb.org/v1/breweries"

    def search_by_city(self, city: str, state: Optional[str] = None) -> List[Dict]:
        """
        Search for breweries by city name using Open Brewery DB API.

        Args:
            city: City name (e.g., "Cambridge")
            state: Optional state name for more precise filtering (e.g., "Massachusetts")

        Returns:
            List of brewery dictionaries from the API

        API Documentation: https://www.openbrewerydb.org/documentation#by_city
        """
        try:
            # Build query parameters
            params = {"by_city": city, "per_page": 50}  # Max results per request

            logger.info(f"Searching breweries in {city}" + (f", {state}" if state else ""))

            response = requests.get(self.BASE_URL, params=params, timeout=10)
            response.raise_for_status()

            breweries = response.json()

            # Filter by state if provided (API doesn't always filter correctly)
            if state and breweries:
                breweries = [
                    b for b in breweries
                    if b.get("state_province", "").lower() == state.lower()
                ]

            logger.info(f"Found {len(breweries)} breweries in {city}")
            return breweries

        except requests.exceptions.RequestException as e:
            logger.error(f"API request failed for city {city}: {e}")
            return []
        except Exception as e:
            logger.error(f"Unexpected error searching breweries in {city}: {e}", exc_info=True)
            return []
