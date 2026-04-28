from typing import TypedDict, List, Set, Dict, Any

class CrawlerState(TypedDict):
    """
    Central state tracking for the B2B Lead Discovery Crawler agent workflow.
    """
    current_url: str
    page_html: str
    page_text: str
    links: List[str]
    scored_links: List[Dict[str, Any]]
    frontier: List[str]
    visited: Set[str]
    domain_scores: Dict[str, float]
    results: List[Dict[str, Any]]
    depth: int
