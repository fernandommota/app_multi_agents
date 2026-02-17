"""
Multi-agent brewery analysis pipeline using LangGraph.

This package provides a LangGraph-based orchestration system for analyzing
breweries in Ivy League cities and generating strategic reports in Portuguese.

Main exports:
    - get_graph: Get the compiled LangGraph StateGraph
    - GraphState: Pydantic model for shared agent state

Usage:
    from app.agents import get_graph, GraphState

    graph = get_graph()
    state = GraphState(user_query="Cervejarias com perfil frutado")
    result = graph.invoke(state)
    print(result.final_report)
"""

from app.agents.graph import get_graph
from app.agents.state import GraphState, RankedCity

__all__ = ["get_graph", "GraphState", "RankedCity"]
