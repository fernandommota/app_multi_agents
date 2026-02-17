from fastapi import FastAPI, HTTPException
from app.services.log import get_logger
from app.models.brewery import Brewery as BreweryModel, BreweryInputDataModel
from app.services.ollama import get_ollama_service
from app.services.web_scraping import get_scraping_service
from app.services.chroma import ChromaService
from app.tools.search_local import SearchLocalTool
from app.tools.search_api import SearchAPITool
from app.tools.search_vector_db import SearchVectorDBTool
from app.agents import get_graph, GraphState

# Initialize logger
logger = get_logger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Multi-Agents API",
    description="API for managing multi-agent pipelines with ChromaDB and Ollama",
    version="1.0.0"
)

# Initialize services
ollama = get_ollama_service()
scraper = get_scraping_service()
chroma = ChromaService()

# Initialize tools
local_search = SearchLocalTool()
api_search = SearchAPITool()
vector_search = SearchVectorDBTool(chroma_service=chroma)

@app.on_event("startup")
async def startup_event():
    """Application startup event."""
    logger.info("Application starting up...")
    logger.info("Ollama service initialized")


@app.on_event("shutdown")
async def shutdown_event():
    """Application shutdown event."""
    logger.info("Application shutting down...")


@app.get("/pipeline/analyze-ivy-league-breweries")
def analyze_ivy_league_breweries():
    """
    Pipeline to discover and analyze breweries in Ivy League cities.

    Process:
    1. Get Ivy League cities from local data
    2. Search Open Brewery DB for breweries in each city
    3. Analyze each brewery with Ollama and save to ChromaDB

    Returns:
        Summary statistics of the pipeline execution
    """
    logger.info("Starting Ivy League brewery analysis pipeline")

    # Get Ivy League cities
    cities = local_search.get_ivy_league_cities()
    universities = local_search.get_all_universities()

    # Create city-to-state mapping for better API filtering
    city_state_map = {u["city"]: u["state"] for u in universities if u.get("city") and u.get("state")}

    logger.info(f"Processing {len(cities)} Ivy League cities: {cities}")

    stats = {
        "cities_processed": 0,
        "breweries_found": 0,
        "breweries_analyzed": 0,
        "breweries_failed": 0,
        "errors": []
    }

    # Process each city
    for city in cities:
        state = city_state_map.get(city)
        stats["cities_processed"] += 1

        # Search for breweries in this city
        breweries = api_search.search_by_city(city, state)
        stats["breweries_found"] += len(breweries)

        # Analyze each brewery
        for brewery_data in breweries:
            try:
                # Convert API response to BreweryInputDataModel format
                brewery_input = BreweryInputDataModel(
                    id=brewery_data.get("id"),
                    name=brewery_data.get("name"),
                    brewery_type=brewery_data.get("brewery_type", "unknown"),
                    address_1=brewery_data.get("address_1"),
                    address_2=brewery_data.get("address_2"),
                    address_3=brewery_data.get("address_3"),
                    city=brewery_data.get("city"),
                    state_province=brewery_data.get("state_province"),
                    postal_code=brewery_data.get("postal_code"),
                    country=brewery_data.get("country"),
                    longitude=brewery_data.get("longitude"),
                    latitude=brewery_data.get("latitude"),
                    phone=brewery_data.get("phone"),
                    website_url=brewery_data.get("website_url"),
                )

                # Call analyze_brewery function directly
                analyze_brewery(brewery_input)
                stats["breweries_analyzed"] += 1

            except Exception as e:
                stats["breweries_failed"] += 1
                error_msg = f"Failed to analyze {brewery_data.get('name', 'Unknown')}: {str(e)}"
                stats["errors"].append(error_msg)
                logger.error(error_msg, exc_info=True)

    logger.info(f"Pipeline complete: {stats['breweries_analyzed']}/{stats['breweries_found']} breweries analyzed")
    return stats

@app.get("/analyze-brewery", response_model=BreweryModel)
def analyze_brewery(brewery_data: BreweryInputDataModel, model: str = "llama3:8b", temperature: float = 0.3):
    """
    Analyze brewery data and generate structured portfolio analysis.

    Takes brewery information from Open Brewery DB format and uses Ollama
    to generate a comprehensive analysis including:
    - Portfolio summary and detailed description
    - List of beer styles produced
    - Complete flavor profile analysis with evidence

    Args:
        brewery_data: Brewery information from Open Brewery DB
        model: Ollama model to use for analysis (default: llama3)
        temperature: Temperature for generation (default: 0.3)

    Returns:
        Structured Brewery analysis with flavor profile
    """
    logger.info(f"Analyzing brewery: {brewery_data.name} (ID: {brewery_data.id})")

    try:
        # Build brewery information text from input data
        brewery_info_parts = [
            f"Brewery Name: {brewery_data.name}",
            f"Type: {brewery_data.brewery_type}",
        ]

        if brewery_data.city and brewery_data.state:
            brewery_info_parts.append(f"Location: {brewery_data.city}, {brewery_data.state}")
        elif brewery_data.city:
            brewery_info_parts.append(f"City: {brewery_data.city}")

        if brewery_data.country:
            brewery_info_parts.append(f"Country: {brewery_data.country}")

        if brewery_data.website_url:
            brewery_info_parts.append(f"Website: {brewery_data.website_url}")

        if brewery_data.phone:
            brewery_info_parts.append(f"Phone: {brewery_data.phone}")

        if brewery_data.address_1:
            address = brewery_data.address_1
            if brewery_data.city and brewery_data.state and brewery_data.postal_code:
                address += f", {brewery_data.city}, {brewery_data.state} {brewery_data.postal_code}"
            brewery_info_parts.append(f"Address: {address}")

        brewery_info = "\n".join(brewery_info_parts)

        logger.debug(f"Constructed brewery info:\n{brewery_info}")

        # Fetch website content if URL is provided
        if brewery_data.website_url:
            logger.info(f"Fetching website content from: {brewery_data.website_url}")
            web_content = scraper.extract_brewery_info(brewery_data.website_url)

            if web_content.get('success'):
                logger.info(f"Successfully scraped website content ({len(web_content.get('summary', ''))} chars)")
                brewery_info_parts.append(f"\n--- Website Content ---\n{web_content['summary']}")
                brewery_info = "\n".join(brewery_info_parts)
            else:
                logger.warning(f"Failed to scrape website: {web_content.get('error', 'Unknown error')}")

        # Generate structured analysis using Ollama
        brewery = ollama.generate_brewery_analysis(
            brewery_id=str(brewery_data.id),
            brewery_info=brewery_info,
            model=model,
            temperature=temperature
        )

        # Add all geographic and contact information to the brewery object
        brewery.city = brewery_data.city
        brewery.state = brewery_data.state or brewery_data.state_province
        brewery.state_province = brewery_data.state_province
        brewery.country = brewery_data.country
        brewery.address_1 = brewery_data.address_1
        brewery.address_2 = brewery_data.address_2
        brewery.address_3 = brewery_data.address_3
        brewery.street = brewery_data.street
        brewery.postal_code = brewery_data.postal_code
        brewery.latitude = brewery_data.latitude
        brewery.longitude = brewery_data.longitude
        brewery.phone = brewery_data.phone
        brewery.website_url = brewery_data.website_url

        logger.info(f"Successfully analyzed brewery: {brewery.name}")
        logger.debug(f"Generated {len(brewery.beer_styles)} beer styles")
        logger.debug(f"Location: {brewery.city}, {brewery.state}")

        # Count present flavor profiles
        present_flavors = sum(
            1 for attr in dir(brewery.flavor_profile)
            if not attr.startswith('_')
            and hasattr(getattr(brewery.flavor_profile, attr), 'present')
            and getattr(brewery.flavor_profile, attr).present
        )
        logger.debug(f"Flavor profiles present: {present_flavors}")

        # Save to ChromaDB
        try:
            chroma.add_documents(
                ids=[str(brewery.id)],
                documents=[brewery.model_dump_json()]
            )
            logger.info(f"Saved brewery {brewery.id} to ChromaDB")
        except Exception as chroma_error:
            # Log error but don't fail the request
            logger.error(f"Failed to save to ChromaDB: {chroma_error}", exc_info=True)

        return brewery

    except Exception as e:
        logger.error(f"Brewery analysis failed for {brewery_data.name}: {e}", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Analysis failed: {str(e)}"
        )

@app.get("/query-breweries")
def query_breweries(query: str, n_results: int = 5):
    """
    Query the ChromaDB collection for breweries matching the search text.

    Uses semantic search to find breweries based on portfolio descriptions,
    beer styles, and flavor profiles.

    Args:
        query: Search text (e.g., "IPA with citrus flavors", "stout brewery")
        n_results: Maximum number of results to return (default: 5)

    Returns:
        ChromaDB query results with matching breweries
    """
    logger.info(f"Querying breweries with: '{query}' (n_results={n_results})")

    # Use SearchVectorDBTool for querying
    results = vector_search.search_breweries(query, n_results)

    # Check if we got any results
    num_results = len(results.get('ids', [[]])[0])

    if num_results == 0:
        logger.warning(f"No breweries found for query: '{query}'")
    else:
        logger.info(f"Found {num_results} matching breweries")

    return results

@app.get("/agent/brewery-strategic-report")
def brewery_strategic_report(user_query: str):
    """
    Multi-agent pipeline for strategic brewery market analysis.

    Orchestrates 4 agents via LangGraph in a sequential pipeline:
    1. CitySearchAgent - Retrieve Ivy League cities from local JSON
    2. BreweryAnalyticsAgent - Rank cities by market share (city_total / global_total)
    3. BreweryRetrievalAgent - Vector search for breweries matching user query
    4. ReportGeneratorAgent - Generate Portuguese strategic report

    The agents coordinate through a shared GraphState object.

    Args:
        user_query: Business query in Portuguese
                   (e.g., "Cervejarias com perfil frutado")

    Returns:
        {
            "final_report": str,
            "top_cities": List[Dict],
            "analytics": Dict,
            "errors": List[str] | None
        }

    Example:
        GET /agent/brewery-strategic-report?user_query=Cervejarias%20frutadas

        Response:
        {
            "final_report": "RESUMO EXECUTIVO\n...",
            "top_cities": [
                {
                    "city": "Philadelphia",
                    "state": "Pennsylvania",
                    "total_breweries": 23,
                    "market_share": 0.45
                }
            ],
            "analytics": {
                "total_cities": 8,
                "total_breweries": 51,
                "top_city": "Philadelphia",
                "top_city_market_share": 0.45
            },
            "errors": null
        }
    """

    logger.info(f"Starting multi-agent brewery analysis for query: '{user_query}'")

    try:
        initial_state = GraphState(user_query=user_query)
        graph = get_graph()

        logger.info("Executing LangGraph workflow")
        final_state = graph.invoke(initial_state)

        final_report = final_state.get("final_report", "")
        ranked_cities = final_state.get("ranked_cities", [])
        analytics_metrics = final_state.get("analytics_metrics", {})
        filtered_breweries = final_state.get("filtered_breweries", [])
        errors = final_state.get("errors", [])

        result = {
            "final_report": final_report,
            "top_cities": [
                {
                    "city": c.city,
                    "state": c.state,
                    "total_breweries": c.total_breweries,
                    "market_share": c.market_share
                }
                for c in ranked_cities[:3]
            ],
            "analytics": analytics_metrics,
            "errors": errors if errors else None
        }

        logger.info(
            f"Multi-agent analysis complete | "
            f"Report: {len(final_report)} chars | "
            f"Cities ranked: {len(ranked_cities)} | "
            f"Breweries analyzed: {len(filtered_breweries)} | "
            f"Errors: {len(errors)}"
        )

        return result

    except Exception as e:
        logger.error("Multi-agent brewery analysis failed", exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Multi-agent analysis failed: {str(e)}"
        )



