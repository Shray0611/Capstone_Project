import sys
import os

print("="*60)
print(">>> B2B LEAD DISCOVERY - INTENT-DRIVEN ENGINE")
print("="*60)

# 1. Ask for input instantly before loading heavy dependencies
if len(sys.argv) > 1:
    user_intent = ' '.join(sys.argv[1:]).strip()
else:
    user_intent = input("\n? What do you sell or who are you looking for? (e.g. 'I sell AI automation'): ").strip()
    
if not user_intent:
    print("No input provided. Execution aborted.")
    sys.exit(0)

# 2. Now load the heavy AI Modules
print("\n[System] Loading AI Modules... (This takes a few seconds)")

from scraper.graph import create_scraper_graph
from config import SEED_URLS
import json
import requests
from dotenv import load_dotenv
from scraper.query_generator import generate_queries
from scraper.extractor import extract_leads_from_text

def run_lead_crawler():
    load_dotenv()

    # 1. Determine Search Mode
    if user_intent.startswith("http://") or user_intent.startswith("https://"):
        search_queries = [user_intent] # Direct URL mode
        print(f"\n[Direct Mode] Using URL directly: {user_intent}")
    else:
        print(f"\n[Query Gen] Converting intent to B2B search queries...")
        search_queries = generate_queries(user_intent)
        print(f"[Success] Generated {len(search_queries)} strategic queries.")

    # 2. Setup Loop Variables
    all_leads = []
    kg_entities = {} # use dict for deduplication by id
    kg_relationships = []
    visited_lead_urls = set()
    graph_app = create_scraper_graph()
    
    # 3. Execute Loop over Queries
    for i, query in enumerate(search_queries, 1):
        print(f"\n" + "-"*40)
        print(f"TASK {i}/{len(search_queries)}: {query}")
        print("-"*40)
        
        # Determine current seed URLs
        if query.startswith("http"):
            query_seeds = [query]
        else:
            serp_key = os.environ.get("SERPAPI_API_KEY", "")
            if not serp_key:
                print("[Error] Missing SERPAPI_API_KEY. Skipping search.")
                continue
            
            try:
                params = {"q": query, "api_key": serp_key, "engine": "google", "num": 2}
                res = requests.get("https://serpapi.com/search.json", params=params)
                res.raise_for_status()
                query_seeds = [r["link"] for r in res.json().get("organic_results", []) if "link" in r][:2]
            except Exception as e:
                print(f"[Search Error] {e}")
                continue

        if not query_seeds:
            continue

        # 4. Run LangGraph Crawler for these seeds
        for start_url in query_seeds:
            print(f"\n[Crawl] Starting Graph on: {start_url}")
            initial_state = {
                "current_url": start_url, "page_html": "", "page_text": "",
                "links": [], "scored_links": [], "frontier": [],
                "visited": set(), "domain_scores": {}, "results": [], "depth": 0
            }
            
            try:
                final_state = graph_app.invoke(initial_state, config={"recursion_limit": 50})
                
                # 5. Extract Leads from highest scoring pages
                results = final_state.get("results", [])
                sorted_results = sorted(results, key=lambda x: x.get("domain_score_total", 0), reverse=True)
                
                for res in sorted_results[:1]: # Extract only top 1 page per branch to save time/tokens
                    if res['url'] in visited_lead_urls: continue
                    
                    print(f"  [AI Extract] Analyzing: {res['url']}")
                    extracted_data = extract_leads_from_text(res.get("full_text", ""), user_intent)
                    
                    if extracted_data:
                        if "leads" in extracted_data:
                            for lead in extracted_data["leads"]:
                                # Simple deduplication by company name
                                name_key = lead.get("company_name", "").lower().strip()
                                if name_key and name_key not in [l.get("company_name", "").lower().strip() for l in all_leads]:
                                    lead["source_url"] = res['url']
                                    all_leads.append(lead)
                        
                        if "knowledge_graph" in extracted_data:
                            kg_data = extracted_data["knowledge_graph"]
                            for entity in kg_data.get("entities", []):
                                ent_id = entity.get("id")
                                if ent_id:
                                    kg_entities[ent_id] = entity
                            for rel in kg_data.get("relationships", []):
                                kg_relationships.append(rel)
                    
                    visited_lead_urls.add(res['url'])
                    
            except Exception as e:
                print(f"  [Graph Error] {e}")

    # 6. Save final consolidated results
    os.makedirs("data", exist_ok=True)
    with open("data/leads.json", "w", encoding="utf-8") as f:
        json.dump({"total_leads": len(all_leads), "leads": all_leads}, f, indent=4)
        
    with open("data/knowledge_graph.json", "w", encoding="utf-8") as f:
        json.dump({
            "entities": list(kg_entities.values()),
            "relationships": kg_relationships
        }, f, indent=4)
         
    print("\n" + "="*60)
    print(f"FINAL SUCCESS: Discovered {len(all_leads)} Unique B2B Leads!")
    print(f"📁 Leads saved to: data/leads.json")
    print(f"📁 Knowledge Graph saved to: data/knowledge_graph.json")
    print("="*60)

if __name__ == "__main__":
    run_lead_crawler()
