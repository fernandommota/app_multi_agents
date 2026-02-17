"""
Web scraping service for extracting content from brewery websites.

This module provides utilities for fetching and parsing web content,
specifically optimized for brewery websites.
"""

import requests
from bs4 import BeautifulSoup
from typing import Optional, Dict, Any
from urllib.parse import urlparse
import re

from app.services.log import get_logger

logger = get_logger(__name__)


class WebScrapingService:
    """Service for scraping and parsing web content."""

    def __init__(
        self,
        timeout: int = 10,
        max_content_length: int = 10000,
        user_agent: str = "Mozilla/5.0 (compatible; BreweryAnalyzer/1.0)"
    ):
        """
        Initialize web scraping service.

        Args:
            timeout: Request timeout in seconds
            max_content_length: Maximum characters to extract
            user_agent: User agent string for requests
        """
        self.timeout = timeout
        self.max_content_length = max_content_length
        self.headers = {
            'User-Agent': user_agent,
            'Accept': 'text/html,application/xhtml+xml',
            'Accept-Language': 'en-US,en;q=0.9',
        }

    def fetch_website_content(self, url: str) -> Optional[Dict[str, Any]]:
        """
        Fetch and parse content from a website.

        Args:
            url: Website URL to fetch

        Returns:
            Dictionary containing:
                - success: Whether fetch was successful
                - url: Original URL
                - content: Extracted text content
                - title: Page title
                - meta_description: Meta description if available
                - error: Error message if failed

        Example:
            >>> scraper = WebScrapingService()
            >>> result = scraper.fetch_website_content("https://example.com")
            >>> if result['success']:
            ...     print(result['content'])
        """
        logger.info(f"Fetching content from: {url}")

        try:
            # Validate URL
            if not self._is_valid_url(url):
                logger.warning(f"Invalid URL: {url}")
                return {
                    "success": False,
                    "url": url,
                    "error": "Invalid URL format"
                }

            # Make request
            response = requests.get(
                url,
                headers=self.headers,
                timeout=self.timeout,
                allow_redirects=True
            )
            response.raise_for_status()

            # Parse HTML
            soup = BeautifulSoup(response.content, 'html.parser')

            # Extract content
            content_dict = {
                "success": True,
                "url": url,
                "final_url": response.url,  # After redirects
                "title": self._extract_title(soup),
                "meta_description": self._extract_meta_description(soup),
                "content": self._extract_main_content(soup),
                "beer_menu": self._extract_beer_menu(soup),
                "about": self._extract_about_section(soup)
            }

            logger.info(f"Successfully fetched {len(content_dict['content'])} characters from {url}")
            return content_dict

        except requests.exceptions.Timeout:
            logger.warning(f"Timeout fetching {url}")
            return {
                "success": False,
                "url": url,
                "error": "Request timeout"
            }

        except requests.exceptions.RequestException as e:
            logger.warning(f"Request error for {url}: {e}")
            return {
                "success": False,
                "url": url,
                "error": f"Request failed: {str(e)}"
            }

        except Exception as e:
            logger.error(f"Unexpected error fetching {url}: {e}", exc_info=True)
            return {
                "success": False,
                "url": url,
                "error": f"Parsing failed: {str(e)}"
            }

    def _is_valid_url(self, url: str) -> bool:
        """Validate URL format."""
        try:
            result = urlparse(url)
            return all([result.scheme, result.netloc])
        except Exception:
            return False

    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract page title."""
        title_tag = soup.find('title')
        return title_tag.get_text(strip=True) if title_tag else ""

    def _extract_meta_description(self, soup: BeautifulSoup) -> str:
        """Extract meta description."""
        meta = soup.find('meta', attrs={'name': 'description'})
        if meta and meta.get('content'):
            return meta.get('content', '').strip()
        return ""

    def _extract_main_content(self, soup: BeautifulSoup) -> str:
        """
        Extract main text content from page.

        Removes scripts, styles, and navigation elements.
        """
        # Remove unwanted elements
        for element in soup(['script', 'style', 'nav', 'header', 'footer', 'aside']):
            element.decompose()

        # Get text
        text = soup.get_text(separator='\n', strip=True)

        # Clean up whitespace
        lines = [line.strip() for line in text.split('\n') if line.strip()]
        text = '\n'.join(lines)

        # Truncate if needed
        if len(text) > self.max_content_length:
            text = text[:self.max_content_length] + "..."

        return text

    def _extract_beer_menu(self, soup: BeautifulSoup) -> str:
        """
        Extract beer menu or tap list if available.

        Looks for common beer menu patterns.
        """
        beer_keywords = ['beer', 'tap', 'menu', 'brew', 'ale', 'ipa', 'stout', 'lager']

        # Look for sections with beer-related keywords
        for keyword in beer_keywords:
            # Try to find divs or sections with beer-related classes or ids
            sections = soup.find_all(['div', 'section', 'ul'],
                                    class_=re.compile(keyword, re.I))

            if not sections:
                sections = soup.find_all(['div', 'section', 'ul'],
                                        id=re.compile(keyword, re.I))

            if sections:
                # Extract text from first matching section
                for section in sections[:1]:  # Just first match
                    text = section.get_text(separator='\n', strip=True)
                    if len(text) > 50:  # Only if substantial content
                        logger.debug(f"Found beer menu section with keyword: {keyword}")
                        return text[:2000]  # Limit length

        return ""

    def _extract_about_section(self, soup: BeautifulSoup) -> str:
        """
        Extract 'About' section if available.

        Looks for about/story/history sections.
        """
        about_keywords = ['about', 'story', 'history', 'who we are', 'our brewery']

        for keyword in about_keywords:
            # Look for headings with about-related text
            headings = soup.find_all(['h1', 'h2', 'h3'],
                                     string=re.compile(keyword, re.I))

            for heading in headings:
                # Get the next few paragraphs after this heading
                content = []
                for sibling in heading.find_next_siblings(['p', 'div'])[:3]:
                    text = sibling.get_text(strip=True)
                    if text:
                        content.append(text)

                if content:
                    logger.debug(f"Found about section with keyword: {keyword}")
                    return '\n'.join(content)[:1500]

        return ""

    def extract_brewery_info(self, url: str) -> Dict[str, Any]:
        """
        Extract brewery-specific information from website.

        Convenience method that fetches and formats content
        specifically for brewery analysis.

        Args:
            url: Brewery website URL

        Returns:
            Formatted dictionary with brewery information

        Example:
            >>> scraper = WebScrapingService()
            >>> info = scraper.extract_brewery_info("https://brewery.com")
            >>> print(info['summary'])
        """
        result = self.fetch_website_content(url)

        if not result['success']:
            return result

        # Build formatted summary for LLM
        summary_parts = []

        if result.get('title'):
            summary_parts.append(f"Website Title: {result['title']}")

        if result.get('meta_description'):
            summary_parts.append(f"Description: {result['meta_description']}")

        if result.get('about'):
            summary_parts.append(f"\nAbout:\n{result['about']}")

        if result.get('beer_menu'):
            summary_parts.append(f"\nBeer Menu/Offerings:\n{result['beer_menu']}")

        if result.get('content') and not result.get('about'):
            # If no about section, include general content
            summary_parts.append(f"\nWebsite Content:\n{result['content'][:3000]}")

        result['summary'] = '\n\n'.join(summary_parts)
        return result


# Global instance
_scraping_service: Optional[WebScrapingService] = None


def get_scraping_service(
    timeout: int = 10,
    max_content_length: int = 10000
) -> WebScrapingService:
    """
    Get the global web scraping service instance.

    Args:
        timeout: Request timeout in seconds
        max_content_length: Maximum content length

    Returns:
        WebScrapingService instance

    Example:
        >>> from app.services.web_scraping import get_scraping_service
        >>> scraper = get_scraping_service()
        >>> result = scraper.fetch_website_content("https://example.com")
    """
    global _scraping_service

    if _scraping_service is None:
        _scraping_service = WebScrapingService(
            timeout=timeout,
            max_content_length=max_content_length
        )

    return _scraping_service
