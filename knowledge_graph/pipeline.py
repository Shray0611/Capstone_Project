from knowledge_graph.graph_builder import GraphBuilder
from knowledge_graph.entity_resolution import EntityResolver
from knowledge_graph.enrichment import query_dbpedia
import uuid

class KnowledgeGraphPipeline:
    def __init__(self):
        self.graph = GraphBuilder()
        self.resolver = EntityResolver()

    def process_profile(self, profile):
        """
        Receives a profile dictionary from the extraction module.
        Returns the company ID (new or existing).
        """
        main_name = self._get_main_company_name(profile)
        if not main_name:
            return None

        # 1. Check for duplicates in the graph
        existing_companies = self._find_potential_matches(main_name)
        best_match_id = None
        for existing in existing_companies:
            # Build attribute dict for existing company (from graph)
            attrs_existing = {
                "location": existing.get("location", ""),
                "industry": existing.get("industry", "")
            }
            attrs_new = {
                "location": profile.get("location", ""),
                "industry": profile.get("topics", [])[0] if profile.get("topics") else ""
            }
            if self.resolver.is_same_company(main_name, attrs_new,
                                             existing["name"], attrs_existing):
                best_match_id = existing["id"]
                break

        # 2. If match found, merge into existing node; otherwise create new
        if best_match_id:
            # Update existing company with new facts
            self._update_company(best_match_id, profile)
            company_id = best_match_id
        else:
            company_id = self.graph.add_or_update_company(profile)

        # 3. Enrich with external data (optional, can be async)
        enriched = query_dbpedia(main_name)
        if enriched:
            self._apply_enrichment(company_id, enriched)

        return company_id

    def _get_main_company_name(self, profile):
        # Use same logic as in graph builder; perhaps a dedicated field
        orgs = [e["text"] for e in profile["entities"] if e["type"] == "ORG"]
        return orgs[0] if orgs else None

    def _find_potential_matches(self, name):
        # Query Neo4j for companies with similar normalized names
        # Normalize the search name first
        from knowledge_graph.graph_builder import normalize_name
        normalized = normalize_name(name)
        # Use first significant token for broad matching
        token = normalized.split()[0] if normalized.split() else ""
        
        with self.graph.driver.session() as session:
            result = session.run(
                "MATCH (c:Company) WHERE c.normalized_name CONTAINS $token "
                "RETURN c.name AS name, c.id AS id, c.location AS location, "
                "c.topics AS topics, c.normalized_name AS normalized_name",
                token=token
            )
            records = [record.data() for record in result]
            # Extract industry from topics if available
            for rec in records:
                topics = rec.get("topics", [])
                rec["industry"] = topics[0] if topics else ""
            return records

    def _update_company(self, company_id, profile):
        # Same as add_or_update but targeting an existing ID
        pass

    def _apply_enrichment(self, company_id, data):
        with self.graph.driver.session() as session:
            session.run(
                "MATCH (c:Company {id: $id}) "
                "SET c.dbpedia_abstract = $abstract, "
                "    c.founding_year = $year, "
                "    c.employees = $employees",
                id=company_id, abstract=data.get("abstract"),
                year=data.get("founding_year"), employees=data.get("employees")
            )