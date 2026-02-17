import json
from typing import Dict, Any

from app.agents.state import GraphState, RankedCity
from app.tools.search_local import SearchLocalTool
from app.tools.search_api import SearchAPITool
from app.tools.search_vector_db import SearchVectorDBTool
from app.services.ollama import get_ollama_service
from app.services.chroma import ChromaService
from app.services.log import get_logger

logger = get_logger(__name__)


def city_search_agent(state: GraphState) -> GraphState:
    """
    Agent 1: Get Ivy League cities and store in state.

    This agent fetches all Ivy League universities from local JSON data
    and extracts unique city/state pairs for further processing.

    Uses:
        SearchLocalTool.get_all_universities()

    Updates:
        state.ivy_cities - List of {city, state} dicts

    Args:
        state: Current graph state with user_query

    Returns:
        Updated state with ivy_cities populated

    Example:
        >>> state = GraphState(user_query="Cervejarias com IPA")
        >>> state = city_search_agent(state)
        >>> print(state.ivy_cities)
        [{'city': 'Cambridge', 'state': 'Massachusetts'}, ...]
    """
    logger.info("CitySearchAgent: Fetching Ivy League cities from local data")

    try:
        tool = SearchLocalTool()
        universities = tool.get_all_universities()

        # Extract unique city/state pairs
        ivy_cities = [
            {"city": u["city"], "state": u["state"]}
            for u in universities
            if u.get("city") and u.get("state")
        ]

        state.ivy_cities = ivy_cities
        logger.info(f"CitySearchAgent: Found {len(ivy_cities)} Ivy League cities: {[c['city'] for c in ivy_cities]}")

    except Exception as e:
        error_msg = f"CitySearchAgent failed: {str(e)}"
        logger.error(error_msg, exc_info=True)
        state.errors.append(error_msg)

    return state


def brewery_analytics_agent(state: GraphState) -> GraphState:
    """
    Agent 2: Fetch breweries for each city, compute metrics, and rank cities.

    For each Ivy League city, this agent:
    - Fetches breweries from Open Brewery DB API
    - Counts total breweries for each city
    - Computes the percentage (city_total / global_total)
    - Ranks cities by percentage in descending order

    Uses:
        SearchAPITool.search_by_city(city, state)

    Updates:
        state.ranked_cities - Cities ranked by percentage (descending)
        state.analytics_metrics - Aggregate statistics
    """
    logger.info("BreweryAnalyticsAgent: Analyzing breweries across Ivy League cities")

    if not state.ivy_cities:
        error_msg = "BreweryAnalyticsAgent: No ivy_cities in state. CitySearchAgent may have failed."
        logger.error(error_msg)
        state.errors.append(error_msg)
        return state

    try:
        tool = SearchAPITool()
        raw_city_data = []
        total_breweries = 0

        # First pass: collect totals per city
        for city_info in state.ivy_cities:
            city = city_info["city"]
            state_name = city_info["state"]

            logger.debug(f"Fetching breweries for {city}, {state_name}")

            breweries = tool.search_by_city(city, state_name)
            total = len(breweries)

            raw_city_data.append({
                "city": city,
                "state": state_name,
                "total": total
            })

            total_breweries += total

        # Second pass: compute percentage participation
        ranked_cities = []
        for data in raw_city_data:
            percentage = (
                data["total"] / total_breweries
                if total_breweries > 0 else 0.0
            )

            ranked_cities.append(
                RankedCity(
                    city=data["city"],
                    state=data["state"],
                    total_breweries=data["total"],
                    market_share=percentage
                )
            )

        # Rank by percentage (descending)
        ranked = sorted(
            ranked_cities,
            key=lambda x: x.market_share,
            reverse=True
        )

        state.ranked_cities = ranked
        state.analytics_metrics = {
            "total_cities": len(ranked),
            "total_breweries": total_breweries,
            "top_city": ranked[0].city if ranked else None,
            "top_city_market_share": ranked[0].market_share if ranked else 0.0
        }

        if ranked:
            logger.info(
                f"BreweryAnalyticsAgent: Ranked {len(ranked)} cities. "
                f"Top: {ranked[0].city} "
                f"({ranked[0].market_share:.2%} of total breweries)"
            )
        else:
            logger.info("BreweryAnalyticsAgent: No cities ranked.")

    except Exception as e:
        error_msg = f"BreweryAnalyticsAgent failed: {str(e)}"
        logger.error(error_msg, exc_info=True)
        state.errors.append(error_msg)

    return state


def brewery_retrieval_agent(state: GraphState) -> GraphState:
    """
    Agent 3: Semantic retrieval + geographic enforcement.

    This agent retrieves relevant breweries semantically
    and enforces geographic constraints.
    """

    logger.info("BreweryRetrievalAgent: Starting retrieval")

    if not state.ranked_cities:
        error_msg = "No ranked_cities found."
        logger.error(error_msg)
        state.errors.append(error_msg)
        return state

    try:
        top_cities = [c.city for c in state.ranked_cities[:3]]

        # Normalize for case-insensitive matching
        top_cities_normalized = {city.strip().lower() for city in top_cities}

        enhanced_query = (
            f"{state.user_query}. "
            f"Cities: {', '.join(top_cities)}."
        )

        tool = SearchVectorDBTool(chroma_service=ChromaService())
        results = tool.search_breweries(enhanced_query, n_results=20)

        breweries = []
        raw_docs = results.get("documents", [[]])[0]

        logger.info(f"Found {len(raw_docs)} matching breweries in vector DB")
        logger.info(f"Top cities filter (normalized): {top_cities_normalized}")

        # Debug: collect unique cities from ChromaDB
        cities_in_db = set()

        for doc in raw_docs:
            try:
                brewery_data = json.loads(doc)
                brewery_city = brewery_data.get("city", "")

                # Track cities found in DB for debugging
                if brewery_city:
                    cities_in_db.add(brewery_city)

                # Normalize brewery city for comparison
                brewery_city_normalized = brewery_city.strip().lower() if brewery_city else ""

                # Case-insensitive geographic filter
                if brewery_city_normalized not in top_cities_normalized:
                    continue

                breweries.append(brewery_data)

            except json.JSONDecodeError:
                logger.warning("Invalid JSON document skipped")

        logger.info(f"Unique cities found in ChromaDB results: {cities_in_db}")
        logger.info(
            f"Retrieved {len(breweries)} breweries "
            f"(after geographic filtering)"
        )

        state.filtered_breweries = breweries

    except Exception as e:
        error_msg = f"BreweryRetrievalAgent failed: {str(e)}"
        logger.error(error_msg, exc_info=True)
        state.errors.append(error_msg)

    return state



def report_generator_agent(state: GraphState) -> GraphState:
    """
    Agent 4: Deterministic strategic report generator.

    Enhancements:
    - Enforced structured output
    - Mandatory flavor_profile references
    - Lower temperature
    - No speculative recommendations
    """

    logger.info("ReportGeneratorAgent: Generating structured strategic report")

    try:
        from app.agents.prompts import build_report_prompt

        prompt = build_report_prompt(
            user_query=state.user_query,
            ranked_cities=state.ranked_cities,
            filtered_breweries=state.filtered_breweries,
            analytics_metrics=state.analytics_metrics
        )

        ollama = get_ollama_service()

        response = ollama.generate(
            model="llama3:8b",
            prompt=prompt,
            temperature=0.2  # 🔒 Reduced randomness
        )

        report = response.get("response", "").strip()

        # 🔒 Guardrail: enforce data usage
        if not state.filtered_breweries:
            logger.warning("No filtered breweries found. Report should reflect this.")

        state.final_report = report

        logger.info(f"Report generated ({len(report)} chars)")
        logger.debug(f"Report preview: {report[:200]}")

    except Exception as e:
        error_msg = f"ReportGeneratorAgent failed: {str(e)}"
        logger.error(error_msg, exc_info=True)
        state.errors.append(error_msg)
        state.final_report = f"[ERRO] Falha na geração do relatório: {str(e)}"

    return state
