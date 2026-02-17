"""
LangGraph StateGraph orchestration for multi-agent brewery analysis pipeline.

This module defines the StateGraph that coordinates the execution of 4 agents
in a linear pipeline to generate strategic brewery reports.

Workflow:
    START → city_search → brewery_analytics → brewery_retrieval → report_generator → END

The graph is compiled once and reused across requests (singleton pattern)
for optimal performance.
"""

from langgraph.graph import StateGraph, END
from app.agents.state import GraphState
from app.agents.nodes import (
    city_search_agent,
    brewery_analytics_agent,
    brewery_retrieval_agent,
    report_generator_agent
)
from app.services.log import get_logger

logger = get_logger(__name__)


def create_brewery_analysis_graph() -> StateGraph:
    """
    Create and compile the LangGraph StateGraph for brewery analysis.

    The graph orchestrates 4 agents in sequence:
    1. CitySearchAgent - Get Ivy League cities from local JSON
    2. BreweryAnalyticsAgent - Fetch breweries and rank cities by density
    3. BreweryRetrievalAgent - Search ChromaDB for breweries matching query
    4. ReportGeneratorAgent - Generate Portuguese strategic report with Ollama

    Each agent reads from and writes to the shared GraphState object,
    which accumulates data as it flows through the pipeline.

    Returns:
        Compiled StateGraph ready for execution via .invoke()

    Example:
        >>> graph = create_brewery_analysis_graph()
        >>> initial_state = GraphState(user_query="Cervejarias com IPA")
        >>> final_state = graph.invoke(initial_state)
        >>> print(final_state.final_report)
    """
    logger.info("Creating brewery analysis StateGraph")

    # Initialize graph with GraphState schema
    graph = StateGraph(GraphState)

    # Add agent nodes
    # Each node is a function: (GraphState) -> GraphState
    graph.add_node("city_search", city_search_agent)
    graph.add_node("brewery_analytics", brewery_analytics_agent)
    graph.add_node("brewery_retrieval", brewery_retrieval_agent)
    graph.add_node("report_generator", report_generator_agent)

    logger.debug("Added 4 agent nodes to graph")

    # Define edges (linear pipeline - no conditional routing)
    # Execution flow: START → city_search → brewery_analytics → ...
    graph.set_entry_point("city_search")
    graph.add_edge("city_search", "brewery_analytics")
    graph.add_edge("brewery_analytics", "brewery_retrieval")
    graph.add_edge("brewery_retrieval", "report_generator")
    graph.add_edge("report_generator", END)

    logger.debug("Configured linear pipeline edges")

    # Compile the graph
    # Compilation validates the graph structure and optimizes execution
    compiled_graph = graph.compile()

    logger.info("Brewery analysis StateGraph compiled successfully")

    return compiled_graph


# Global singleton instance
_graph_instance = None


def get_graph() -> StateGraph:
    """
    Get the compiled brewery analysis graph (singleton pattern).

    The graph compilation is expensive (involves validation and optimization),
    so we compile it once and reuse the same instance across all API requests.

    The graph itself is stateless - state is passed in via .invoke() -
    so it's safe to share the compiled graph across requests.

    Returns:
        Compiled StateGraph instance

    Thread Safety:
        LangGraph handles thread safety internally. Multiple concurrent
        .invoke() calls on the same graph are safe.

    Example:
        >>> graph = get_graph()
        >>> state = GraphState(user_query="Cervejarias frutadas")
        >>> result = graph.invoke(state)
    """
    global _graph_instance

    if _graph_instance is None:
        logger.info("Initializing brewery analysis graph (first time)")
        _graph_instance = create_brewery_analysis_graph()
    else:
        logger.debug("Reusing existing graph instance")

    return _graph_instance
