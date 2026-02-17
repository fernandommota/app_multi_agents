import json
import os
from typing import List, Dict


class SearchLocalTool:
    """Local institutional data search tool for Ivy League universities"""

    def __init__(self):
        # Use absolute path relative to the project root
        project_root = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
        self.data_file = os.path.join(project_root, "data", "ivy_league_universities.json")
        self._data = None

    def _load_data(self) -> Dict:
        """
        Load data from JSON file (cached after first load).

        Returns:
            Dictionary containing ivy_league_universities data
        """
        if self._data is None:
            with open(self.data_file, 'r', encoding='utf-8') as f:
                    self._data = json.load(f)

        return self._data

    def get_all_universities(self) -> List[Dict]:
        """
        Get all Ivy League universities with metadata.

        Returns:
            List of universities with name, city, state, founded, population
        """
        data = self._load_data()
        return data.get("ivy_league_universities", [])

    def get_ivy_league_cities(self) -> List[str]:
        """
        Extract unique cities from Ivy League universities.

        Returns:
            List of city names (e.g., ['Cambridge', 'New Haven', ...])
        """
        universities = self.get_all_universities()
        cities = {university.get("city") for university in universities if university.get("city")}
        return sorted(list(cities))