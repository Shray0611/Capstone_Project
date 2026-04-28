from neo4j import GraphDatabase, basic_auth
from knowledge_graph.config import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD
import uuid

class GraphBuilder:
    def __init__(self):
        self.driver = GraphDatabase.driver(NEO4J_URI, auth=(NEO4J_USER, NEO4J_PASSWORD))

    def close(self):
        self.driver.close()

    def add_or_update_company(self, profile):
        """
        profile: dictionary from extraction module, e.g.:
        {
            "url": "https://...",
            "entities": [{"text": "Acme Corp", "type": "ORG"}, {"text": "John Doe", "type": "PERSON"}],
            "relations": [{"subject": "Acme Corp", "predicate": "acquired", "object": "BetaCorp"}],
            "topics": ["cybersecurity", "AI"]
        }
        Also expect a 'normalized_name' (from extraction) for the main company.
        """
        with self.driver.session() as session:
            # 1. Create or merge the main company node
            main_company = self._get_main_company(profile)  # to be defined
            company_id = session.execute_write(self._merge_company_node, main_company, profile)

            # 2. Create related entities (people, products, etc.) and relationships
            for entity in profile.get("entities", []):
                if entity["type"] == "PERSON":
                    session.execute_write(self._merge_person, entity["text"], main_company)
                # Add other types (Product, Location) similarly

            # 3. Create Industry relationships from topics
            for topic in profile.get("topics", []):
                session.execute_write(self._link_industry, main_company, topic)

            # 4. Create relation edges (e.g., acquisitions)
            for rel in profile.get("relations", []):
                session.execute_write(self._create_relation_edge, rel)
            
            return company_id

    def _get_main_company(self, profile):
        # Simplistic: take the most frequent ORG entity, or a designated field
        orgs = [e["text"] for e in profile["entities"] if e["type"] == "ORG"]
        if not orgs:
            return None
        from collections import Counter
        return Counter(orgs).most_common(1)[0][0]

    @staticmethod
    def _merge_company_node(tx, company_name, profile):
        # Normalize name (remove legal suffixes, lowercase)
        normalized = normalize_name(company_name)
        company_id = str(uuid.uuid4())
        query = """
        MERGE (c:Company {normalized_name: $normalized})
        ON CREATE SET c.id = $id, c.name = $name, c.url = $url,
                      c.topics = $topics, c.created_at = datetime()
        ON MATCH SET c.url = coalesce($url, c.url),
                     c.topics = coalesce($topics, c.topics)
        RETURN c.id AS id
        """
        result = tx.run(query, normalized=normalized, id=company_id, name=company_name,
               url=profile.get("url"), topics=profile.get("topics", []))
        record = result.single()
        return record["id"] if record else company_id

    @staticmethod
    def _merge_person(tx, person_name, company_name):
        query = """
        MERGE (p:Person {name: $person_name})
        WITH p
        MATCH (c:Company {name: $company_name})
        MERGE (p)-[:WORKS_AT]->(c)
        """
        tx.run(query, person_name=person_name, company_name=company_name)

    @staticmethod
    def _link_industry(tx, company_name, industry_name):
        query = """
        MERGE (i:Industry {name: $industry})
        WITH i
        MATCH (c:Company {name: $company})
        MERGE (c)-[:IN_INDUSTRY]->(i)
        """
        tx.run(query, industry=industry_name, company=company_name)

    @staticmethod
    def _create_relation_edge(tx, rel):
        # rel: {subject, predicate, object}
        if rel["predicate"] == "acquired":
            query = """
            MERGE (s:Company {name: $subj})
            MERGE (o:Company {name: $obj})
            MERGE (s)-[:ACQUIRED]->(o)
            """
            tx.run(query, subj=rel["subject"], obj=rel["object"])
        # Add other relation types (launched, based_in, etc.) similarly

def normalize_name(name):
    """Remove common company suffixes and lowercase."""
    import re
    name = name.lower().strip()
    # Remove punctuation first
    name = re.sub(r'[^\w\s]', ' ', name)
    # Remove common company suffixes
    name = re.sub(r'\b(inc|corp|corporation|llc|ltd|limited|gmbh|co)\b', '', name)
    # Clean up extra whitespace
    name = ' '.join(name.split())
    return name