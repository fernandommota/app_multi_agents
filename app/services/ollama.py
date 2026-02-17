"""
Ollama Service for LLM operations.

This module provides a centralized service for interacting with Ollama,
including text generation, chat, embeddings, and model management.

Usage:
    from app.services.ollama import get_ollama_service

    ollama = get_ollama_service()
    response = ollama.generate("llama3", "Tell me a joke")
"""

import os
import json
from typing import Optional, List, Dict, Any, Type, TypeVar, TYPE_CHECKING
from pydantic import BaseModel
from ollama import Client

from app.services.log import get_logger
from app.models.brewery import Brewery


# Type checking imports to avoid circular dependencies
if TYPE_CHECKING:
    from app.models.brewery import Brewery

logger = get_logger(__name__)

# Type variable for generic Pydantic models
T = TypeVar('T', bound=BaseModel)


class OllamaService:
    """Service for managing Ollama LLM operations."""

    _instance = None

    def __new__(cls, host: Optional[str] = None, port: Optional[int] = None):
        """Singleton pattern to ensure only one Ollama client."""
        if cls._instance is None:
            cls._instance = super(OllamaService, cls).__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self, host: Optional[str] = None, port: Optional[int] = None):
        """
        Initialize Ollama service.

        Args:
            host: Ollama host URL (defaults to env var or http://localhost)
            port: Ollama port (defaults to env var or 11434)
        """
        if self._initialized:
            return

        # Get configuration from environment or parameters
        ollama_host = host or os.getenv("OLLAMA_HOST", "http://localhost")
        ollama_port = port or int(os.getenv("OLLAMA_PORT", "11434"))

        # Remove port from host if it's already there
        if ":" in ollama_host.split("//")[-1]:
            self.base_url = ollama_host
        else:
            self.base_url = f"{ollama_host}:{ollama_port}"

        # Initialize client
        try:
            self.client = Client(host=self.base_url)
            logger.info(f"Ollama client initialized at {self.base_url}")
            self._initialized = True
        except Exception as e:
            logger.error(f"Failed to initialize Ollama client: {e}", exc_info=True)
            raise

    def generate(
        self,
        model: str,
        prompt: str,
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Generate text completion using Ollama.

        Args:
            model: Model name (e.g., "llama3", "mistral")
            prompt: Input prompt for generation
            system: Optional system prompt
            temperature: Sampling temperature (0.0 to 1.0)
            max_tokens: Maximum tokens to generate
            stream: Whether to stream the response
            **kwargs: Additional parameters for ollama.generate()

        Returns:
            Response dictionary from Ollama

        Example:
            >>> ollama = OllamaService()
            >>> response = ollama.generate("llama3", "Explain Python")
            >>> print(response['response'])
        """
        logger.info(f"Generating with model '{model}': {prompt[:50]}...")

        try:
            options = {
                "temperature": temperature,
            }
            if max_tokens:
                options["num_predict"] = max_tokens

            response = self.client.generate(
                model=model,
                prompt=prompt,
                system=system,
                stream=stream,
                options=options,
                **kwargs
            )

            logger.debug(f"Generation completed. Response length: {len(response.get('response', ''))}")
            return response

        except Exception as e:
            logger.error(f"Generation failed: {e}", exc_info=True)
            raise

    def chat(
        self,
        model: str,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        stream: bool = False,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Chat with Ollama using conversation history.

        Args:
            model: Model name (e.g., "llama3", "mistral")
            messages: List of message dicts with 'role' and 'content'
            temperature: Sampling temperature (0.0 to 1.0)
            stream: Whether to stream the response
            **kwargs: Additional parameters for ollama.chat()

        Returns:
            Response dictionary from Ollama

        Example:
            >>> ollama = OllamaService()
            >>> messages = [
            ...     {"role": "user", "content": "Hello!"},
            ...     {"role": "assistant", "content": "Hi! How can I help?"},
            ...     {"role": "user", "content": "Tell me about Python"}
            ... ]
            >>> response = ollama.chat("llama3", messages)
            >>> print(response['message']['content'])
        """
        logger.info(f"Chat with model '{model}': {len(messages)} messages")

        try:
            options = {"temperature": temperature}

            response = self.client.chat(
                model=model,
                messages=messages,
                stream=stream,
                options=options,
                **kwargs
            )

            logger.debug(f"Chat completed. Response: {response.get('message', {}).get('content', '')[:100]}")
            return response

        except Exception as e:
            logger.error(f"Chat failed: {e}", exc_info=True)
            raise

    def generate_structured(
        self,
        model: str,
        prompt: str,
        response_model: Type[T],
        system: Optional[str] = None,
        temperature: float = 0.3,
        **kwargs
    ) -> T:
        """
        Generate structured output using Pydantic model schema.

        This method uses Ollama's structured output capability to generate
        JSON responses that conform to a Pydantic model schema.

        Args:
            model: Model name (e.g., "llama3", "mistral")
            prompt: Input prompt for generation
            response_model: Pydantic model class to use as schema
            system: Optional system prompt
            temperature: Sampling temperature (lower for more consistent JSON)
            **kwargs: Additional parameters for ollama.generate()

        Returns:
            Instance of response_model populated with generated data

        Raises:
            ValidationError: If response doesn't match schema
            JSONDecodeError: If response isn't valid JSON

        Example:
            >>> from app.models.brewery import Brewery
            >>> ollama = OllamaService()
            >>> brewery = ollama.generate_structured(
            ...     model="llama3",
            ...     prompt="Analyze this brewery: 10 Barrel Brewing...",
            ...     response_model=Brewery
            ... )
            >>> print(brewery.name)
        """
        logger.info(f"Generating structured output with model '{model}' for {response_model.__name__}")

        try:
            # Get JSON schema from Pydantic model
            schema = response_model.model_json_schema()
            logger.debug(f"Using schema: {json.dumps(schema, indent=2)[:200]}...")

            # Generate with format parameter for structured output
            response = self.client.generate(
                model=model,
                prompt=prompt,
                system=system,
                format=schema,
                options={"temperature": temperature},
                **kwargs
            )

            # Parse JSON response
            response_text = response['response']
            logger.debug(f"Raw response: {response_text[:200]}...")

            # Validate and create model instance
            result = response_model.model_validate_json(response_text)
            logger.info(f"Successfully generated structured output for {response_model.__name__}")

            return result

        except Exception as e:
            logger.error(f"Structured generation failed: {e}", exc_info=True)
            raise

    def generate_brewery_analysis(
        self,
        brewery_id: str,
        brewery_info: str,
        model: str = "llama3",
        temperature: float = 0.3
    ) -> 'Brewery':
        """
        Generate brewery analysis with structured Brewery model output.

        Convenience method specifically for analyzing breweries and returning
        a validated Brewery object.

        Args:
            brewery_id: UUID string for the brewery
            brewery_info: Information about the brewery to analyze
            model: Model to use for analysis
            temperature: Sampling temperature

        Returns:
            Validated Brewery object

        Example:
            >>> ollama = OllamaService()
            >>> brewery = ollama.generate_brewery_analysis(
            ...     brewery_id="ef970757-fe42-416f-931d-722451f1f59c",
            ...     brewery_info="10 Barrel Brewing Co is known for IPAs...",
            ...     model="llama3"
            ... )
            >>> print(f"{brewery.name}: {brewery.portfolio_summary}")
        """

        logger.info(f"Analyzing brewery: {brewery_info[:50]}...")

        # Construct detailed prompt for brewery analysis
        prompt = f"""Analyze the following brewery information and extract structured data.

Brewery ID: {brewery_id}
Information: {brewery_info}

Please analyze this brewery and provide:
1. The brewery name, type, and classification
2. A portfolio summary (2-3 sentences)
3. A detailed portfolio description
4. List of beer styles they produce
5. Complete flavor profile analysis with evidence from the provided information

For the flavor profile, analyze each category:
- fruit_forward: citrus, tropical, berry, stone fruit flavors
- hop_forward: bitter, floral, piney, earthy hop characteristics
- malt_forward: caramel, toffee, bread, biscuit malt flavors
- sour_or_tart: acidic, funky, wild fermentation characteristics
- roasted_or_smoky: coffee, chocolate, ash, smoke flavors
- spiced_or_herbal: pepper, herbs, botanical characteristics
- sweet_or_dessert_like: vanilla, pastry, candy, lactose sweetness
- barrel_aged_or_wood_influenced: oak, bourbon, wine barrel characteristics

For each flavor present, indicate:
- intensity: "primary" (dominant), "secondary" (noticeable), or "subtle" (minor)
- subtypes: specific flavor notes (e.g., ["citrus", "tropical"] for fruit_forward)
- evidence: quotes or facts from the source supporting this classification

Return ONLY the JSON object, no additional text."""

        system_prompt = """You are a beer and brewery expert analyzer. Your task is to analyze brewery information and extract structured data about their portfolio and flavor profiles. Be factual and base all classifications on the provided information. If a flavor characteristic is not mentioned or evident, mark it as not present."""

        return self.generate_structured(
            model=model,
            prompt=prompt,
            response_model=Brewery,
            system=system_prompt,
            temperature=temperature
        )

# Global instance
_ollama_service: Optional[OllamaService] = None


def get_ollama_service(
    host: Optional[str] = None,
    port: Optional[int] = None
) -> OllamaService:
    """
    Get the global Ollama service instance.

    Args:
        host: Optional Ollama host URL
        port: Optional Ollama port

    Returns:
        OllamaService instance

    Example:
        >>> from app.services.ollama import get_ollama_service
        >>> ollama = get_ollama_service()
        >>> response = ollama.generate("llama3", "Hello!")
    """
    global _ollama_service

    if _ollama_service is None:
        _ollama_service = OllamaService(host=host, port=port)

    return _ollama_service


# Convenience function for quick generation
def generate_text(model: str, prompt: str, **kwargs) -> str:
    """
    Quick text generation function.

    Args:
        model: Model name
        prompt: Input prompt
        **kwargs: Additional arguments for generate()

    Returns:
        Generated text string

    Example:
        >>> from app.services.ollama import generate_text
        >>> text = generate_text("llama3", "Write a haiku")
        >>> print(text)
    """
    ollama_service = get_ollama_service()
    response = ollama_service.generate(model, prompt, **kwargs)
    return response.get('response', '')
