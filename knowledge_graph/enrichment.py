from SPARQLWrapper import SPARQLWrapper, JSON
import urllib.parse

DBPEDIA_SPARQL = "https://dbpedia.org/sparql"

def query_dbpedia(company_name):
    # Try to find a resource with exact label match after normalization
    sparql = SPARQLWrapper(DBPEDIA_SPARQL)
    query = f"""
    PREFIX dbo: <http://dbpedia.org/ontology/>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    SELECT ?abstract ?foundingYear ?numEmployees WHERE {{
      ?s rdfs:label "{company_name}"@en .
      OPTIONAL {{ ?s dbo:abstract ?abstract FILTER(lang(?abstract)='en') }}
      OPTIONAL {{ ?s dbo:foundingYear ?foundingYear }}
      OPTIONAL {{ ?s dbo:numberOfEmployees ?numEmployees }}
    }} LIMIT 1
    """
    sparql.setQuery(query)
    sparql.setReturnFormat(JSON)
    try:
        results = sparql.query().convert()
        if results["results"]["bindings"]:
            bind = results["results"]["bindings"][0]
            return {
                "abstract": bind.get("abstract", {}).get("value", None),
                "founding_year": bind.get("foundingYear", {}).get("value", None),
                "employees": bind.get("numEmployees", {}).get("value", None)
            }
    except:
        pass
    return None