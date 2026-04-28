from langgraph.graph import StateGraph, END
from scraper.state import CrawlerState
from scraper.agents import (
    fetch_node, extract_node, score_node, 
    select_node, memory_node
)
from config import MAX_PAGES

def should_continue(state: CrawlerState) -> str:
    """Conditional edge from memory node to dictating the loop."""
    frontier = state.get("frontier", [])
    depth = state.get("depth", 0)
    
    # Loop until: max_pages reached OR frontier empty
    if depth < MAX_PAGES and len(frontier) > 0:
        return "fetch_next"
    else:
        return "end"
        
def route_fetch(state: CrawlerState) -> dict:
    """Pop the next URL from the frontier so fetch_node can grab it."""
    frontier = state.get("frontier", []).copy()
    if not frontier:
        return {} # Should not hit if conditionals work properly
        
    next_url = frontier.pop(0) # FIFO queue
    # We remove it from frontier and assign to current_url
    return {"current_url": next_url, "frontier": frontier}

def create_scraper_graph():
    """Builds and compiles the LangGraph State Graph."""
    
    workflow = StateGraph(CrawlerState)
    
    # 1. Add nodes
    workflow.add_node("fetch_agent", fetch_node)
    workflow.add_node("extract_agent", extract_node)
    workflow.add_node("score_agent", score_node)
    workflow.add_node("select_agent", select_node)
    workflow.add_node("memory_agent", memory_node)
    
    # Intermediate node to update current_url from frontier
    workflow.add_node("route_agent", route_fetch) 

    # 2. Add standard edges Let's map out the linear flow 
    workflow.add_edge("fetch_agent", "extract_agent")
    workflow.add_edge("extract_agent", "score_agent")
    workflow.add_edge("score_agent", "select_agent")
    workflow.add_edge("select_agent", "memory_agent")
    
    # 3. Add Conditional edges
    workflow.add_conditional_edges(
        "memory_agent",
        should_continue,
        {
            "fetch_next": "route_agent",
            "end": END
        }
    )
    
    # route_agent goes back to fetch
    workflow.add_edge("route_agent", "fetch_agent")
    
    # Set the entry point
    workflow.set_entry_point("fetch_agent")
    
    return workflow.compile()
