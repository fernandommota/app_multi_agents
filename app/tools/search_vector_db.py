from typing import List, Dict, Any, Optional
from app.services.chroma import ChromaService
from app.services.log import get_logger

logger = get_logger(__name__)


class SearchVectorDBTool:
    """Tool for searching ChromaDB vector database for brewery information"""

    def __init__(self, chroma_service: Optional[ChromaService] = None):
        """
        Initialize the vector database search tool.

        Args:
            chroma_service: Optional ChromaService instance. If not provided, creates a new one.
        """
        self.chroma_service = chroma_service if chroma_service else ChromaService()

    def search_breweries(self, query: str, n_results: int = 5) -> Dict[str, Any]:
        """
        Search the ChromaDB collection for breweries matching the query text.

        Uses semantic search to find breweries based on portfolio descriptions,
        beer styles, and flavor profiles.

        Args:
            query: Search text (e.g., "IPA with citrus flavors", "stout brewery")
            n_results: Maximum number of results to return (default: 5)

        Returns:
            Dictionary containing:
                - ids: List of brewery IDs matching the query
                - documents: List of brewery documents (JSON strings)
                - distances: List of similarity scores (lower = better match)
                - metadatas: List of metadata (if available)

        Example:
            >>> tool = SearchVectorDBTool()
            >>> results = tool.search_breweries("hoppy IPA", n_results=3)
            >>> print(f"Found {len(results['ids'][0])} breweries")
        """
        try:
            logger.info(f"Searching vector DB with query: '{query}' (n_results={n_results})")

            results = self.chroma_service.query_collection(
                query=[query],
                n_results=n_results
            )

            num_results = len(results.get('ids', [[]])[0])
            logger.info(f"Found {num_results} matching breweries in vector DB")

            return results

        except Exception as e:
            logger.error(f"Vector DB search failed for query '{query}': {e}", exc_info=True)
            # Return empty results instead of raising
            return {
                'ids': [[]],
                'documents': [[]],
                'distances': [[]],
                'metadatas': [[]]
            }

    
