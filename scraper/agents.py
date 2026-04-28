import time
import random
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from typing import Dict, Any

from config import (
    KEYWORDS, POSITIVE_URL_KEYWORDS, NEGATIVE_URL_KEYWORDS,
    COMPANY_TERMS, USER_AGENTS, CRAWL_DELAY, TOP_K_LINKS
)
from scraper.state import CrawlerState

def fetch_node(state: CrawlerState) -> dict:
    """Fetches the HTML of the current_url from the state."""
    url = state["current_url"]
    print(f"\n[FetchAgent] Fetching URL: {url}")
    
    headers = {"User-Agent": random.choice(USER_AGENTS)}
    time.sleep(CRAWL_DELAY) # Respectful scraping

    try:
        response = requests.get(url, headers=headers, timeout=10)
        
        # We only care about HTML
        if 'text/html' not in response.headers.get('Content-Type', ''):
            return {"page_html": "", "page_text": ""}
            
        page_html = response.text
        return {"page_html": page_html}
    except Exception as e:
        print(f"[FetchAgent] Error fetching {url}: {e}")
        return {"page_html": "", "page_text": ""}

def extract_node(state: CrawlerState) -> dict:
    """Extracts text and normalizes links from HTML."""
    html = state.get("page_html", "")
    current_url = state["current_url"]
    visited = state.get("visited", set())
    
    if not html:
        return {"links": [], "page_text": ""}
        
    soup = BeautifulSoup(html, "html.parser")
    
    # 1. Extract text (remove scripts, styles)
    for element in soup(["script", "style", "nav", "footer"]):
        element.decompose()
    page_text = " ".join(soup.stripped_strings)
    
    # 2. Extract links
    raw_links = []
    for a_tag in soup.find_all("a", href=True):
        href = a_tag["href"].strip()
        if not href or href.startswith(("javascript:", "mailto:", "tel:", "#")):
            continue
            
        # Normalize relative links
        absolute_url = urljoin(current_url, href)
        
        # Very basic check to avoid fragments and revisit
        absolute_url = absolute_url.split("#")[0]
        
        if absolute_url not in visited and absolute_url != current_url:
            raw_links.append(absolute_url)
    
    # Deduplicate within this page
    unique_links = list(set(raw_links))
    print(f"[ExtractAgent] Found {len(unique_links)} unique valid links.")
    
    return {"links": unique_links, "page_text": page_text, "page_html": ""} # clear html to save memory

def score_node(state: CrawlerState) -> dict:
    """Scores the links based on the keyword logic requested."""
    links = state.get("links", [])
    page_text_lower = state.get("page_text", "").lower()
    domain_scores = state.get("domain_scores", {})
    
    scored_links = []
    
    # Check if page has keywords
    page_has_keywords = any(kw in page_text_lower for kw in KEYWORDS)
    
    for link in links:
        score = 0.0
        link_lower = link.lower()
        domain = urlparse(link).netloc
        
        # +2 if URL contains "company", "about", "product"
        if any(kw in link_lower for kw in POSITIVE_URL_KEYWORDS):
            score += 2.0
            
        # -2 if URL contains "blog", "privacy", "login"
        if any(kw in link_lower for kw in NEGATIVE_URL_KEYWORDS):
            score -= 2.0
            
        # +2 if PAGE text contains keywords
        if page_has_keywords:
            score += 2.0
            
        # Add historical domain score if exists
        score += domain_scores.get(domain, 0.0)
        
        scored_links.append({
            "url": link,
            "score": score
        })
        
    print(f"[ScoreAgent] Scored {len(scored_links)} links.")
    return {"scored_links": scored_links}

def select_node(state: CrawlerState) -> dict:
    """Selects top-K links to add to the frontier."""
    scored_links = state.get("scored_links", [])
    frontier = state.get("frontier", []).copy() # Avoid mutating original list directly
    
    # Sort by score descending
    sorted_links = sorted(scored_links, key=lambda x: x["score"], reverse=True)
    
    # Select Top-K
    top_k = sorted_links[:TOP_K_LINKS]
    
    for item in top_k:
        if item["url"] not in frontier:
            frontier.append(item["url"])
            
    print(f"[SelectAgent] Selected Top-{len(top_k)} links. Frontier size: {len(frontier)}")
    return {"frontier": frontier}

def memory_node(state: CrawlerState) -> dict:
    """Updates memory: visited lists, domain_scores, results, and depth."""
    current_url = state["current_url"]
    visited = state.get("visited", set()).copy()
    page_text_lower = state.get("page_text", "").lower()
    domain_scores = state.get("domain_scores", {}).copy()
    results = state.get("results", []).copy()
    
    current_domain = urlparse(current_url).netloc
    
    # Update state history
    visited.add(current_url)
    
    # Reward Logic
    # +1 if page contains "company", "Inc", "Ltd"
    if any(ct in page_text_lower for ct in COMPANY_TERMS):
        domain_scores[current_domain] = domain_scores.get(current_domain, 0.0) + 1.0
        
    # +0.5 if relevant keywords present
    detected_keywords = [kw for kw in KEYWORDS if kw in page_text_lower]
    if detected_keywords:
        domain_scores[current_domain] = domain_scores.get(current_domain, 0.0) + 0.5
        
    # Build result
    result_entry = {
        "url": current_url,
        "domain_score_total": domain_scores.get(current_domain, 0.0),
        "snippet": state.get("page_text", "")[:150] + "..." if state.get("page_text") else "No text extracted",
        "detected_keywords": detected_keywords,
        "full_text": state.get("page_text", "") # Stored for Module 2 Extractor
    }
    results.append(result_entry)
    
    print(f"[MemoryAgent] Updated depth to: {state['depth'] + 1}. Visited URLs total: {len(visited)}")
    
    # Pop the current url from frontier so if we loop back we don't fetch it again
    # Technically we didn't add it in the frontier here but just making sure it works
    # Wait, the frontier is treated as a queue.
    frontier = state.get("frontier", []).copy()
    if current_url in frontier:
        frontier.remove(current_url)
        
    # Advance depth
    new_depth = state.get("depth", 0) + 1
    
    return {
        "visited": visited,
        "domain_scores": domain_scores,
        "results": results,
        "depth": new_depth,
        "frontier": frontier
    }
