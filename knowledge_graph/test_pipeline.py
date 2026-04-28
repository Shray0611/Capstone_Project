"""
Comprehensive test of the Knowledge Graph Pipeline
Tests deduplication, entity resolution, and graph building
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from knowledge_graph.pipeline import KnowledgeGraphPipeline
from knowledge_graph.config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD
from neo4j import GraphDatabase

def create_sample_profiles():
    """
    Create 8-10 sample extraction profiles with:
    - Two groups of duplicate companies
    - Various relations
    - Realistic company names and topics
    """
    profiles = [
        # Group 1: Acme Corp duplicates (3 variations)
        {
            "url": "https://techcrunch.com/acme-corp-funding",
            "entities": [
                {"text": "Acme Corp", "type": "ORG"},
                {"text": "John Smith", "type": "PERSON"},
                {"text": "San Francisco", "type": "LOCATION"}
            ],
            "relations": [
                {"subject": "Acme Corp", "predicate": "acquired", "object": "StartupXYZ"}
            ],
            "topics": ["cybersecurity", "cloud computing"],
            "location": "San Francisco",
            "industry": "cybersecurity"
        },
        {
            "url": "https://linkedin.com/company/acme-corporation",
            "entities": [
                {"text": "Acme Corporation", "type": "ORG"},
                {"text": "Jane Doe", "type": "PERSON"},
                {"text": "San Francisco", "type": "LOCATION"}
            ],
            "relations": [],
            "topics": ["cybersecurity", "AI"],
            "location": "San Francisco",
            "industry": "cybersecurity"
        },
        {
            "url": "https://news.com/acme-inc-expansion",
            "entities": [
                {"text": "Acme Inc.", "type": "ORG"},
                {"text": "Bob Johnson", "type": "PERSON"},
                {"text": "SF", "type": "LOCATION"}
            ],
            "relations": [],
            "topics": ["cybersecurity"],
            "location": "San Francisco",
            "industry": "cybersecurity"
        },
        
        # Group 2: TechVentures duplicates (2 variations)
        {
            "url": "https://crunchbase.com/techventures",
            "entities": [
                {"text": "TechVentures LLC", "type": "ORG"},
                {"text": "Alice Chen", "type": "PERSON"},
                {"text": "New York", "type": "LOCATION"}
            ],
            "relations": [
                {"subject": "TechVentures LLC", "predicate": "acquired", "object": "DataCorp"}
            ],
            "topics": ["fintech", "blockchain"],
            "location": "New York",
            "industry": "fintech"
        },
        {
            "url": "https://bloomberg.com/techventures-ipo",
            "entities": [
                {"text": "TechVentures", "type": "ORG"},
                {"text": "Michael Brown", "type": "PERSON"},
                {"text": "NYC", "type": "LOCATION"}
            ],
            "relations": [],
            "topics": ["fintech", "AI"],
            "location": "New York",
            "industry": "fintech"
        },
        
        # Distinct companies (no duplicates)
        {
            "url": "https://techcrunch.com/cloudify-series-b",
            "entities": [
                {"text": "Cloudify Systems", "type": "ORG"},
                {"text": "Sarah Williams", "type": "PERSON"},
                {"text": "Seattle", "type": "LOCATION"}
            ],
            "relations": [],
            "topics": ["cloud computing", "DevOps"],
            "location": "Seattle",
            "industry": "cloud computing"
        },
        {
            "url": "https://venturebeat.com/quantum-leap-ai",
            "entities": [
                {"text": "Quantum Leap AI", "type": "ORG"},
                {"text": "David Park", "type": "PERSON"},
                {"text": "Boston", "type": "LOCATION"}
            ],
            "relations": [
                {"subject": "Quantum Leap AI", "predicate": "acquired", "object": "ML Innovations"}
            ],
            "topics": ["AI", "machine learning"],
            "location": "Boston",
            "industry": "AI"
        },
        {
            "url": "https://forbes.com/green-energy-solutions",
            "entities": [
                {"text": "Green Energy Solutions", "type": "ORG"},
                {"text": "Emma Davis", "type": "PERSON"},
                {"text": "Austin", "type": "LOCATION"}
            ],
            "relations": [],
            "topics": ["renewable energy", "sustainability"],
            "location": "Austin",
            "industry": "renewable energy"
        },
        {
            "url": "https://wired.com/neural-networks-inc",
            "entities": [
                {"text": "Neural Networks Inc", "type": "ORG"},
                {"text": "Kevin Zhang", "type": "PERSON"},
                {"text": "Palo Alto", "type": "LOCATION"}
            ],
            "relations": [],
            "topics": ["AI", "deep learning"],
            "location": "Palo Alto",
            "industry": "AI"
        },
        {
            "url": "https://techcrunch.com/blockchain-ventures",
            "entities": [
                {"text": "Blockchain Ventures", "type": "ORG"},
                {"text": "Lisa Martinez", "type": "PERSON"},
                {"text": "Miami", "type": "LOCATION"}
            ],
            "relations": [],
            "topics": ["blockchain", "cryptocurrency"],
            "location": "Miami",
            "industry": "blockchain"
        }
    ]
    
    return profiles

def clear_test_data():
    """Clear existing test data from Neo4j"""
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    with driver.session() as session:
        session.run("MATCH (n) DETACH DELETE n")
    driver.close()
    print("✓ Cleared existing graph data\n")

def query_all_companies(driver):
    """Query all companies from the graph"""
    with driver.session() as session:
        result = session.run("""
            MATCH (c:Company)
            RETURN c.id AS id, c.name AS name, c.normalized_name AS normalized_name, 
                   c.topics AS topics, c.location AS location
            ORDER BY c.name
        """)
        return [record.data() for record in result]

def main():
    print("=" * 80)
    print("KNOWLEDGE GRAPH PIPELINE TEST")
    print("=" * 80)
    print()
    
    # Clear existing data
    print("Step 1: Clearing existing test data...")
    clear_test_data()
    
    # Initialize pipeline
    print("Step 2: Initializing pipeline...")
    pipe = KnowledgeGraphPipeline()
    print("✓ Pipeline initialized\n")
    
    # Create sample profiles
    print("Step 3: Creating sample profiles...")
    profiles = create_sample_profiles()
    print(f"✓ Created {len(profiles)} sample profiles\n")
    
    # Track results
    results = []
    company_id_map = {}  # Track which profiles map to which company IDs
    
    print("Step 4: Processing profiles...")
    print("-" * 80)
    
    for idx, profile in enumerate(profiles, 1):
        main_company = [e["text"] for e in profile["entities"] if e["type"] == "ORG"][0]
        
        print(f"\nProfile {idx}: {main_company}")
        print(f"  URL: {profile['url']}")
        print(f"  Topics: {', '.join(profile['topics'])}")
        
        try:
            company_id = pipe.process_profile(profile)
            
            # Check if this is a new company or merged with existing
            is_new = company_id not in company_id_map.values()
            
            if is_new:
                status = "✓ NEW COMPANY"
            else:
                # Find which previous profile this merged with
                merged_with = [name for name, cid in company_id_map.items() if cid == company_id]
                status = f"✓ MERGED with {merged_with[0]}"
            
            company_id_map[main_company] = company_id
            
            print(f"  Company ID: {company_id}")
            print(f"  Status: {status}")
            
            results.append({
                "profile_num": idx,
                "company_name": main_company,
                "company_id": company_id,
                "is_new": is_new
            })
            
        except Exception as e:
            print(f"  ✗ ERROR: {str(e)}")
            results.append({
                "profile_num": idx,
                "company_name": main_company,
                "company_id": None,
                "error": str(e)
            })
    
    print("\n" + "-" * 80)
    print("\nStep 5: Querying final graph state...")
    print("-" * 80)
    
    # Query all companies from Neo4j
    driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))
    companies = query_all_companies(driver)
    
    print(f"\nTotal companies in graph: {len(companies)}")
    print("\nCompanies stored in Neo4j:")
    print("-" * 80)
    
    for company in companies:
        print(f"\n  Name: {company['name']}")
        print(f"  ID: {company['id']}")
        print(f"  Normalized: {company['normalized_name']}")
        print(f"  Topics: {company.get('topics', [])}")
        print(f"  Location: {company.get('location', 'N/A')}")
    
    driver.close()
    pipe.graph.close()
    
    # Analysis
    print("\n" + "=" * 80)
    print("ANALYSIS")
    print("=" * 80)
    
    print(f"\nProfiles processed: {len(profiles)}")
    print(f"Unique companies created: {len(companies)}")
    print(f"Expected unique companies: 7 (Acme x3 → 1, TechVentures x2 → 1, + 5 distinct)")
    
    # Check duplicate resolution
    print("\n--- Duplicate Resolution Check ---")
    
    # Group 1: Acme Corp variants
    acme_variants = ["Acme Corp", "Acme Corporation", "Acme Inc."]
    acme_ids = [company_id_map.get(name) for name in acme_variants if name in company_id_map]
    acme_merged = len(set(acme_ids)) == 1 if acme_ids else False
    
    print(f"\nAcme Corp variants ({len(acme_variants)}):")
    for name in acme_variants:
        cid = company_id_map.get(name, "N/A")
        print(f"  - {name}: {cid}")
    print(f"  Result: {'✓ CORRECTLY MERGED' if acme_merged else '✗ NOT MERGED'}")
    
    # Group 2: TechVentures variants
    tech_variants = ["TechVentures LLC", "TechVentures"]
    tech_ids = [company_id_map.get(name) for name in tech_variants if name in company_id_map]
    tech_merged = len(set(tech_ids)) == 1 if tech_ids else False
    
    print(f"\nTechVentures variants ({len(tech_variants)}):")
    for name in tech_variants:
        cid = company_id_map.get(name, "N/A")
        print(f"  - {name}: {cid}")
    print(f"  Result: {'✓ CORRECTLY MERGED' if tech_merged else '✗ NOT MERGED'}")
    
    # Overall assessment
    print("\n--- Overall Assessment ---")
    
    errors = [r for r in results if "error" in r]
    if errors:
        print(f"\n✗ Errors encountered: {len(errors)}")
        for err in errors:
            print(f"  - Profile {err['profile_num']} ({err['company_name']}): {err['error']}")
    else:
        print("\n✓ No errors encountered")
    
    if acme_merged and tech_merged and len(companies) == 7:
        print("✓ Resolution logic behaved as expected")
        print("✓ All duplicates correctly merged")
        print("✓ Distinct companies preserved")
    else:
        print("\n⚠ Issues detected:")
        if not acme_merged:
            print("  - Acme Corp variants were not merged")
        if not tech_merged:
            print("  - TechVentures variants were not merged")
        if len(companies) != 7:
            print(f"  - Expected 7 companies, got {len(companies)}")
    
    print("\n" + "=" * 80)
    print("TEST COMPLETE")
    print("=" * 80)

if __name__ == "__main__":
    main()
